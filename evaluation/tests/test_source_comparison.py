"""Deliberately invalid and boundary layouts; all temporary data is authored for tests."""

import math
from pathlib import Path

import numpy as np
import pytest

from evaluation import compare_source
from evaluation.compare_source import (
    Comparison,
    compare,
    load_original,
    quantized_fixture,
    summarize,
)
from evaluation.dataset import (
    CLASS_NAMES,
    SourceItem,
    adapt_development_room,
    allocate_sources,
    source_id,
)
from evaluation.source_audit import OriginalLayout, SourceWindow, audit_source, source_bounds


def _item(
    index: int = 0,
    x: float = 0,
    z: float = 0,
    *,
    width: float = 0.5,
    depth: float = 0.5,
    height: float = 1,
    bottom: float = 0,
    yaw: float = 0,
    category: str = "cabinet",
) -> SourceItem:
    quarter = round(yaw / (math.pi / 2))
    return SourceItem(
        index=index,
        category=category,
        asset_id=f"authored_test_{index}",
        centre_m=(x, bottom + height / 2, z),
        half_extents_m=(width / 2, height / 2, depth / 2),
        yaw_rad=yaw,
        domain_rotation=(-quarter * 90) % 360 if abs(yaw - quarter * math.pi / 2) <= 1e-5 else None,
        support="floor" if abs(bottom) <= 1e-5 else "elevated",
    )


def _layout(items: list[SourceItem], **fields: object) -> OriginalLayout:
    return OriginalLayout.model_validate(
        {
            "source_id": source_id(0),
            "bounds_m": (-2, -2, 2, 2),
            "ceiling_m": 2.5,
            "door_centre_m": (0, -2),
            "door_width_m": 0.9,
            "window_sill_m": 0.9,
            "windows": [],
            "items": items,
            **fields,
        }
    )


def _codes(layout: OriginalLayout) -> set[str]:
    return {finding.code for finding in audit_source(layout).findings}


def test_valid_source_box_is_reachable_and_accounted_for() -> None:
    result = audit_source(_layout([_item()]))
    assert result.passed
    assert result.item_count == 1 and result.access_required == [0]
    assert result.grid_nodes == 80 * 80
    assert 0 < result.reachable_grid_nodes < result.grid_nodes


@pytest.mark.parametrize("penetration,blocked", [(0, False), (1e-7, False), (0.001, True)])
def test_storage_tolerance_does_not_hide_millimetre_overlap(
    penetration: float, blocked: bool
) -> None:
    layout = _layout([_item(0, width=1), _item(1, x=1 - penetration, width=1)])
    assert ("OVERLAP" in _codes(layout)) == blocked


def test_vertical_separation_preserves_ceiling_objects() -> None:
    result = audit_source(_layout([_item(), _item(1, height=0.3, bottom=2.2)]))
    assert result.passed and result.item_count == 2 and result.access_required == [0]
    assert "OVERLAP" in _codes(_layout([_item(), _item(1, bottom=0.999)]))


def test_rotated_collision_uses_oriented_boxes_not_just_bounding_boxes() -> None:
    a = _item(width=2, depth=0.2, yaw=math.pi / 4)
    # Parallel thin boxes have overlapping AABBs but are separated along their short axis.
    b = _item(1, x=0.3, z=0.3, width=2, depth=0.2, yaw=math.pi / 4)
    assert "OVERLAP" not in _codes(_layout([a, b]))
    b = _item(1, x=0.05, z=0.05, width=2, depth=0.2, yaw=math.pi / 4)
    assert "OVERLAP" in _codes(_layout([a, b]))


@pytest.mark.parametrize("yaw", [0, math.pi / 2, math.pi, 3 * math.pi / 2])
def test_all_cardinal_source_axes(yaw: float) -> None:
    a, b, c, d = source_bounds(_item(x=1, z=-1, width=0.8, depth=0.4, yaw=yaw))
    expected = (0.8, 0.4) if round(yaw / (math.pi / 2)) % 2 == 0 else (0.4, 0.8)
    assert (c - a, d - b) == pytest.approx(expected)
    assert ((a + c) / 2, (b + d) / 2) == pytest.approx((1, -1))


@pytest.mark.parametrize("offset,outside", [(0, False), (0.0000001, False), (0.001, True)])
def test_room_boundary_and_storage_roundoff(offset: float, outside: bool) -> None:
    assert ("OUTSIDE" in _codes(_layout([_item(x=1.75 + offset)]))) == outside


@pytest.mark.parametrize(
    "bottom,code,present",
    [
        (-0.005, "BELOW_FLOOR", False),
        (-0.006, "BELOW_FLOOR", True),
        (0.019, "UNSUPPORTED", False),
        (0.021, "UNSUPPORTED", True),
    ],
)
def test_floor_and_support_boundaries(bottom: float, code: str, present: bool) -> None:
    # At -5 mm, this height places the centre at zero: no subtraction roundoff.
    height = 0.01 if code == "BELOW_FLOOR" else 1
    assert (code in _codes(_layout([_item(bottom=bottom, height=height)]))) == present


@pytest.mark.parametrize("wall", [0, 1, 2, 3])
def test_window_projection_on_each_wall(wall: int) -> None:
    x, z = ((0, -1.5), (1.5, 0), (0, 1.5), (-1.5, 0))[wall]
    window = SourceWindow(wall=wall, centre_m=0, width_m=1)
    assert "WINDOW_BLOCKED" in _codes(_layout([_item(x=x, z=z)], windows=[window]))
    assert "WINDOW_BLOCKED" not in _codes(_layout([_item(x=x, z=z, height=0.9)], windows=[window]))


def test_window_depth_inclusive_and_above_sill() -> None:
    window = SourceWindow(wall=1, centre_m=0, width_m=1)
    # 1.0 - 0.4 equals the stored 0.6 constant; 2.0 - 1.4 is one float step above it.
    bounds = (-1, -2, 1, 2)
    assert "WINDOW_BLOCKED" in _codes(_layout([_item(x=0.15)], windows=[window], bounds_m=bounds))
    assert "WINDOW_BLOCKED" not in _codes(
        _layout([_item(x=0.149)], windows=[window], bounds_m=bounds)
    )
    assert "WINDOW_BLOCKED" not in _codes(_layout([_item(x=1.5, z=1)], windows=[window]))


@pytest.mark.parametrize("wall", [0, 1, 2, 3])
def test_sampled_door_swing_finds_blockers_on_every_wall(wall: int) -> None:
    door = ((0, -2), (2, 0), (0, 2), (-2, 0))[wall]
    x, z = ((0.1, -1.6), (1.6, 0.1), (0.1, 1.6), (-1.6, 0.1))[wall]
    assert "DOOR_SAMPLE_BLOCKED" in _codes(_layout([_item(x=x, z=z)], door_centre_m=door))
    assert "DOOR_SAMPLE_BLOCKED" not in _codes(
        _layout([_item(x=x, z=z, bottom=2.2, height=0.3)], door_centre_m=door)
    )


@pytest.mark.parametrize("gap,reachable", [(0.4, False), (0.8, True)])
def test_body_width_instead_of_point_connectivity(gap: float, reachable: bool) -> None:
    width = 4 - gap
    layout = _layout([_item(x=-gap / 2, width=width, depth=0.2), _item(1, z=1.3)])
    result = audit_source(layout)
    assert not any(f.code == "UNREACHABLE" and f.items == [1] for f in result.findings) == reachable


@pytest.mark.parametrize("category", ["nightstand", "chair", "dressing_chair"])
def test_access_exemptions_do_not_remove_objects_from_collision_or_blocking(category: str) -> None:
    barrier = _item(x=-0.2, width=3.6, depth=0.2)
    result = audit_source(_layout([barrier, _item(1, z=1.3, category=category)]))
    assert result.access_required == [0] and "UNREACHABLE" not in {f.code for f in result.findings}
    result = audit_source(
        _layout([_item(x=-0.2, width=3.6, depth=0.2, category=category), _item(1, z=1.3)])
    )
    assert result.access_required == [1]
    assert any(f.code == "UNREACHABLE" and f.items == [1] for f in result.findings)


def test_blocked_entry_is_a_failure_even_without_access_targets() -> None:
    result = audit_source(_layout([_item(z=-1.65, width=2, depth=0.7, category="chair")]))
    assert not result.passed and any(f.code == "NO_ENTRY" for f in result.findings)


@pytest.fixture
def archives(tmp_path: Path) -> tuple:
    split = allocate_sources("source-comparison-tests")
    cache = tmp_path.resolve()
    folder = cache / source_id(0)
    folder.mkdir()
    labels = np.zeros((1, len(CLASS_NAMES) + 2))
    labels[0, CLASS_NAMES.index("cabinet")] = 1
    np.savez(
        folder / "boxes.npz",
        scene_uid=np.array(source_id(0)),
        floor_plan_vertices=np.array([[-2, 0, -2], [2, 0, -2], [2, 0, 2], [-2, 0, 2]]),
        ceiling_height=np.array(2.5),
        door_centre=np.array([0.0, -2.0]),
        door_width=np.array(0.9),
        class_labels=labels,
        translations=np.array([[0.0, 0.5, 0.0]]),
        sizes=np.array([[0.25, 0.5, 0.25]]),
        angles=np.array([[0.0]]),
        jids=np.array(["test"]),
    )
    np.savez(
        folder / "shell.npz",
        window_count=np.array(0),
        windows=np.empty((0, 3)),
        window_sill=np.array(0.9),
    )
    record = adapt_development_room(source_id(0), folder / "boxes.npz", folder / "shell.npz", split)
    return record, cache, split


def test_raw_source_and_actual_checker_both_run_without_mutating_inputs(archives: tuple) -> None:
    record, cache, split = archives
    before = record.model_dump_json()
    result = compare(record, cache, split)
    assert result.source_audit.passed and result.quantized_report.passed
    assert not result.source_error and not result.quantized_error
    assert record.model_dump_json() == before and not record.room.owned_items
    assert summarize([result])["quantized_passes"] == 1


def test_held_out_source_refused_before_any_cache_read(
    archives: tuple, monkeypatch: pytest.MonkeyPatch
) -> None:
    record, cache, split = archives
    record.source_id = split.held_out[0]

    def unexpected(*args: object, **kwargs: object) -> None:
        pytest.fail("held-out contents must not be opened")

    monkeypatch.setattr(Path, "is_symlink", unexpected)
    with pytest.raises(ValueError, match="only allocated development"):
        load_original(record, cache, split)


def test_changed_derivative_is_not_trusted_even_with_original_hashes(archives: tuple) -> None:
    record, cache, split = archives
    record.source_items[0].centre_m = (1, 0.5, 0)
    result = compare(record, cache, split)
    assert result.source_error and not result.source_audit and not result.quantized_report
    summary = summarize([result])
    assert summary["rooms"] == summary["source_errors"] == 1
    assert summary["source_rule_passes"] == summary["quantized_checks"] == 0


def test_missing_raw_archive_is_retained_as_an_error(archives: tuple) -> None:
    record, cache, split = archives
    (cache / record.source_id / "shell.npz").unlink()
    result = compare(record, cache, split)
    assert result.source_error and summarize([result])["source_errors"] == 1


def test_non_cardinal_item_is_not_silently_snapped(archives: tuple) -> None:
    record, cache, split = archives
    layout = load_original(record, cache, split)
    layout.items = [_item(yaw=math.pi / 4)]
    assert audit_source(layout).passed
    with pytest.raises(ValueError, match="non-cardinal"):
        quantized_fixture(layout, record)


def test_conservative_quantization_contains_source_footprint(archives: tuple) -> None:
    record, cache, split = archives
    layout = load_original(record, cache, split)
    layout.items = [_item(x=0.003, z=0.009, width=0.501, depth=0.509, yaw=math.pi / 2)]
    room, plan, _ = quantized_fixture(layout, record)
    item, placement = room.owned_items[0], plan.placements[0]
    a, b, c, d = source_bounds(layout.items[0])
    assert placement.x_cm <= (a + 2) * 100
    assert placement.y_cm <= (b + 2) * 100
    assert placement.x_cm + item.d_cm >= (c + 2) * 100
    assert placement.y_cm + item.w_cm >= (d + 2) * 100


def test_rounded_negative_position_is_not_clamped_to_claim_fit(archives: tuple) -> None:
    record, cache, split = archives
    layout = load_original(record, cache, split)
    layout.items = [_item(x=-1.7500001)]
    assert "OUTSIDE" not in _codes(layout)
    with pytest.raises(ValueError):
        quantized_fixture(layout, record)


def test_errors_and_unrepresentable_cases_stay_in_denominator() -> None:
    summary = summarize(
        [
            Comparison(source_id="test_a", source_error="missing source"),
            Comparison(source_id="test_b", quantized_unrepresentable="negative rounded coordinate"),
            Comparison(source_id="test_c", quantized_error="unexpected checker failure"),
        ]
    )
    assert summary["rooms"] == 3 and summary["source_rule_passes"] == 0
    assert summary["quantized_unrepresentable"] == summary["quantized_errors"] == 1
    assert summary["quantized_checks"] == summary["quantized_passes"] == 0


def test_corrupt_archive_is_retained_without_aborting_other_cases(archives: tuple) -> None:
    record, cache, split = archives
    (cache / record.source_id / "boxes.npz").write_bytes(b"not a zip file")
    result = compare(record, cache, split)
    assert "BadZipFile" in result.source_error
    assert not result.source_audit and not result.quantized_report


def test_actual_checker_exception_is_an_error_not_unrepresentable_input(
    archives: tuple, monkeypatch: pytest.MonkeyPatch
) -> None:
    def failure(*args: object) -> None:
        raise ValueError("authored checker error")

    record, cache, split = archives
    monkeypatch.setattr(compare_source, "verify_plan", failure)
    result = compare(record, cache, split)
    assert result.source_audit.passed and "authored checker error" in result.quantized_error
    assert result.quantized_unrepresentable is None
    assert result.quantized_room and result.quantized_plan and result.quantized_context


def test_nonrepresentable_input_does_not_erase_source_audit(
    archives: tuple, monkeypatch: pytest.MonkeyPatch
) -> None:
    def failure(*args: object) -> None:
        raise compare_source.UnrepresentableLayout("authored rounding limit")

    record, cache, split = archives
    monkeypatch.setattr(compare_source, "quantized_fixture", failure)
    result = compare(record, cache, split)
    assert result.source_audit.passed and "rounding limit" in result.quantized_unrepresentable
    assert result.quantized_error is None and result.quantized_report is None


def test_source_cache_symlink_is_not_followed(archives: tuple) -> None:
    record, cache, split = archives
    path = cache / record.source_id / "boxes.npz"
    original = path.with_name("original.npz")
    path.rename(original)
    path.symlink_to(original)
    result = compare(record, cache, split)
    assert "symlink" in result.source_error
