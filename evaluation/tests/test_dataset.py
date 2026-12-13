"""Authored synthetic arrays exercise source conversion and data-isolation failures."""

from __future__ import annotations

import io
import json
import math
import zipfile
from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError

from evaluation import prepare_data
from evaluation.dataset import (
    CLASS_NAMES,
    DevelopmentRoom,
    SourceSplit,
    adapt_development_room,
    allocate_sources,
    read_npz,
    sha256,
    source_id,
)
from evaluation.prepare_data import fetch_source, validate_development, write_immutable


@pytest.fixture
def split() -> SourceSplit:
    return allocate_sources("test-only")


@pytest.fixture
def arrays() -> tuple[dict[str, np.ndarray], dict[str, np.ndarray]]:
    labels = np.zeros((2, 23), dtype=np.float32)
    labels[0, CLASS_NAMES.index("wardrobe")] = 1
    labels[1, CLASS_NAMES.index("ceiling_lamp")] = 1
    boxes = {
        "scene_uid": np.array(source_id(0)),
        "floor_plan_vertices": np.array(
            [[-2.004, 0, -1.504], [2.004, 0, -1.504], [2.004, 0, 1.504], [-2.004, 0, 1.504]]
        ),
        "ceiling_height": np.array(2.756),
        "door_centre": np.array([-2.004, -0.454]),
        "door_width": np.array(0.9),
        "class_labels": labels,
        "translations": np.array([[0, 1, 0], [0, 2.5, 0]]),
        "sizes": np.array([[0.4, 1, 0.2], [0.2, 0.25, 0.2]]),
        "angles": np.array([[math.pi / 2], [0.0]], dtype=np.float32),
        "jids": np.array(["test_cabinet", "test_lamp"]),
    }
    shell = {
        "window_count": np.array(1),
        "windows": np.array([[0, 0, 1.003]]),
        "window_sill": np.array(0.907),
    }
    return boxes, shell


def _adapt(
    arrays: tuple[dict[str, np.ndarray], dict[str, np.ndarray]], tmp_path: Path, split: SourceSplit
) -> DevelopmentRoom:
    a, b = tmp_path / "boxes.npz", tmp_path / "shell.npz"
    np.savez(a, **arrays[0])
    np.savez(b, **arrays[1])
    return adapt_development_room(source_id(0), a, b, split)


def test_source_conversion_has_explicit_rounding_and_provenance(
    arrays: tuple, tmp_path: Path, split: SourceSplit
) -> None:
    record = _adapt(arrays, tmp_path, split)
    assert record.room.bounding_box() == (400, 300)
    assert record.room.ceiling_height_cm == 275
    assert record.source_dimensions_cm == pytest.approx((400.8, 300.8, 275.6))
    door, window = record.room.openings
    assert (door.wall, door.offset_cm, door.width_cm, door.hinge) == (3, 150, 90, "start")
    assert (window.offset_cm, window.width_cm, window.sill_height_cm) == (150, 101, 90)
    assert record.source_items[0].domain_rotation == 270
    assert record.source_items[0].half_extents_m == (0.4, 1, 0.2)
    assert [i.support for i in record.source_items] == ["floor", "elevated"]
    assert not record.room.owned_items
    assert record.source_hashes["boxes.npz"] == sha256((tmp_path / "boxes.npz").read_bytes())
    assert record == _adapt(arrays, tmp_path, split)


@pytest.mark.parametrize("quarter,expected", [(0, 0), (1, 270), (2, 180), (3, 90)])
def test_source_yaw_is_not_mirrored(
    arrays: tuple, tmp_path: Path, split: SourceSplit, quarter: int, expected: int
) -> None:
    arrays[0]["angles"][0, 0] = quarter * math.pi / 2
    assert _adapt(arrays, tmp_path, split).source_items[0].domain_rotation == expected


def test_non_cardinal_rotation_retained_as_unsupported(
    arrays: tuple, tmp_path: Path, split: SourceSplit
) -> None:
    arrays[0]["angles"][0, 0] = 0.3
    item = _adapt(arrays, tmp_path, split).source_items[0]
    assert item.domain_rotation is None and item.yaw_rad == pytest.approx(0.3)


@pytest.mark.parametrize(
    "wall,centre,hinge",
    [
        (0, [0.0, -1.504], "end"),
        (1, [2.004, 0.0], "end"),
        (2, [0.0, 1.504], "start"),
        (3, [-2.004, 0.0], "start"),
    ],
)
def test_openings_follow_domain_wall_direction(
    arrays: tuple, tmp_path: Path, split: SourceSplit, wall: int, centre: list[float], hinge: str
) -> None:
    arrays[0]["door_centre"] = np.array(centre)
    arrays[1]["window_count"] = np.array(0)
    arrays[1]["windows"] = np.empty((0, 3))
    door = _adapt(arrays, tmp_path, split).room.openings[0]
    assert door.wall == wall and door.hinge == hinge
    assert door.offset_cm in (105, 155)


@pytest.mark.parametrize(
    "failure",
    [
        "nonfinite",
        "negative_size",
        "bad_label",
        "identity",
        "interior_door",
        "nonrectangle",
        "bad_window",
    ],
)
def test_bad_source_fields_are_rejected(
    arrays: tuple, tmp_path: Path, split: SourceSplit, failure: str
) -> None:
    boxes, shell = arrays
    if failure == "nonfinite":
        boxes["ceiling_height"] = np.array(float("nan"))
    elif failure == "negative_size":
        boxes["sizes"][0, 0] = -1
    elif failure == "bad_label":
        boxes["class_labels"][0, 1] = 0.5
    elif failure == "identity":
        boxes["scene_uid"] = np.array(source_id(1))
    elif failure == "interior_door":
        boxes["door_centre"] = np.array([0.0, 0.0])
    elif failure == "nonrectangle":
        boxes["floor_plan_vertices"][0, 0] = -2.0
    else:
        shell["windows"][0, 0] = 0.5
    with pytest.raises(ValueError):
        _adapt(arrays, tmp_path, split)


def test_object_array_cannot_request_pickle_loading(tmp_path: Path) -> None:
    path = tmp_path / "object.npz"
    np.savez(path, values=np.array([{}], dtype=object))
    with pytest.raises(ValueError, match="object"):
        read_npz(path)


def test_oversize_header_rejected_before_allocation(tmp_path: Path) -> None:
    header = io.BytesIO()
    np.lib.format.write_array_header_1_0(
        header, {"descr": "<f8", "fortran_order": False, "shape": (10**12,)}
    )
    path = tmp_path / "huge.npz"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("huge.npy", header.getvalue())
    with pytest.raises(ValueError, match="allocation limit"):
        read_npz(path)


def test_split_is_deterministic_disjoint_and_preserves_inspected_sample(split: SourceSplit) -> None:
    assert split == allocate_sources(split.seed)
    assert split.dev[0] == source_id(0)
    assert len(split.dev) == len(split.held_out) == 20
    assert not set(split.dev) & set(split.held_out)
    payload = split.model_dump()
    payload["held_out"][0] = split.dev[0]
    with pytest.raises(ValidationError, match="cannot repeat"):
        SourceSplit.model_validate(payload)


def test_held_out_refused_before_files_or_network_are_opened(
    tmp_path: Path, split: SourceSplit
) -> None:
    with pytest.raises(ValueError, match="not allocated"):
        adapt_development_room(
            split.held_out[0], tmp_path / "absent-a", tmp_path / "absent-b", split
        )
    with pytest.raises(ValueError, match="only allocated"):
        fetch_source(split.held_out[0], "boxes.npz", tmp_path, split)
    (tmp_path / (split.held_out[0] + ".json")).write_text("Do not parse held-out contents")
    with pytest.raises(ValueError, match="allocation exactly"):
        validate_development(tmp_path, split)


def test_artifacts_are_idempotent_and_never_silently_replaced(tmp_path: Path) -> None:
    path = tmp_path / "manifest.json"
    write_immutable(path, "original")
    write_immutable(path, "original")
    with pytest.raises(ValueError, match="differs"):
        write_immutable(path, "changed")
    assert path.read_text() == "original"


def test_refetch_after_deleted_cache_preserves_receipt(
    tmp_path: Path, split: SourceSplit, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        prepare_data.urllib.request,
        "urlopen",
        lambda *args, **kwargs: io.BytesIO(b"synthetic archive"),
    )
    path = fetch_source(split.dev[0], "boxes.npz", tmp_path, split)
    original_receipt = path.with_suffix(".receipt.json").read_bytes()
    path.unlink()
    assert (
        fetch_source(split.dev[0], "boxes.npz", tmp_path, split).read_bytes()
        == b"synthetic archive"
    )
    assert path.with_suffix(".receipt.json").read_bytes() == original_receipt
    path.write_bytes(b"changed cached content")
    with pytest.raises(ValueError, match="does not match"):
        fetch_source(split.dev[0], "boxes.npz", tmp_path, split)


def test_committed_development_data_matches_allocation() -> None:
    root = Path(__file__).resolve().parents[1] / "data"
    allocated = SourceSplit.model_validate_json((root / "source-split.json").read_text())
    records = validate_development(root / "dev", allocated)
    assert len(records) >= 20
    assert all(record.kind == "dataset_derived_synthetic" for record in records)


def test_asset_attribution_covers_every_development_source_item() -> None:
    root = Path(__file__).resolve().parents[1] / "data"
    allocated = SourceSplit.model_validate_json((root / "source-split.json").read_text())
    records = validate_development(root / "dev", allocated)
    used = {item.asset_id for record in records for item in record.source_items}
    attribution = json.loads((root / "attribution.json").read_text())
    assert {row["model_id"] for row in attribution["assets"]} == used
    assert all(row["licence"] == "CC BY 4.0" for row in attribution["assets"])


@pytest.mark.parametrize("wall,offset", [(0, 200), (1, 150), (2, 99), (3, 49)])
def test_windows_use_wall_relative_offsets_without_mirroring(
    arrays: tuple, tmp_path: Path, split: SourceSplit, wall: int, offset: int
) -> None:
    arrays[1]["windows"][0] = [wall, 0.5, 1.003]
    window = _adapt(arrays, tmp_path, split).room.openings[1]
    assert window.wall == wall and window.offset_cm == offset and window.width_cm == 101
