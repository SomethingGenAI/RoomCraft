"""Preparation tests use invented rooms/arrays only, never actual held-out contents."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import pytest

from evaluation import prefreeze
from evaluation.dataset import CLASS_NAMES, SourceRoom, allocate_sources
from evaluation.prepare_data import fetch_source
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_schema import Plan, Room, VerificationContext
from roomcraft_schema.catalogue import CatalogueFile


@pytest.fixture
def plan() -> prefreeze.PreparationPlan:
    return prefreeze.make_plan(allocate_sources("invented-preparation-fixtures"))


def invented_source(source_id: str) -> SourceRoom:
    """Source ID is allocated, but the geometry and hashes are fabricated test fixtures."""
    return SourceRoom(
        partition="held_out",
        source_id=source_id,
        source_hashes={"boxes.npz": "sha256:" + "1" * 64, "shell.npz": "sha256:" + "2" * 64},
        room=Room(
            schema_version="1.0",
            id="invented_fixture",
            revision=1,
            ceiling_height_cm=275,
            outline=[{"x_cm": x, "y_cm": y} for x, y in [(0, 0), (400, 0), (400, 350), (0, 350)]],
            openings=[
                {
                    "id": "entry",
                    "kind": "door",
                    "wall": 0,
                    "offset_cm": 10,
                    "width_cm": 80,
                    "hinge": "start",
                    "swing": "inward",
                },
                {
                    "id": "window_0",
                    "kind": "window",
                    "wall": 1,
                    "offset_cm": 150,
                    "width_cm": 100,
                    "sill_height_cm": 90,
                },
            ],
        ),
        source_items=[],
        source_dimensions_cm=(400, 350, 275),
        transformations=["invented fixture"],
    )


def test_extension_preserves_every_existing_source(plan: prefreeze.PreparationPlan) -> None:
    original = allocate_sources("invented-preparation-fixtures")
    assert plan.source_split.dev == original.dev
    assert plan.source_split.held_out[:20] == original.held_out
    assert len(set(plan.source_split.held_out)) == 30
    assert not set(plan.source_split.held_out) & set(original.dev)
    assert Counter(r.stratum for r in plan.recipes) == {"common": 12, "varied": 10, "boundary": 8}


def test_duplicate_recipe_and_missing_expansion_fail(plan: prefreeze.PreparationPlan) -> None:
    duplicate = plan.model_copy(deep=True)
    duplicate.recipes[-1] = duplicate.recipes[0]
    with pytest.raises(ValueError, match="exactly once"):
        prefreeze.validate_plan(duplicate)
    reduced = plan.model_copy(deep=True)
    reduced.source_split.held_out = reduced.source_split.held_out[:20]
    with pytest.raises(ValueError, match="30 distinct"):
        prefreeze.validate_plan(reduced)


@pytest.mark.parametrize("which", ["fetch", "adapt"])
def test_seal_rejects_before_io(
    plan: prefreeze.PreparationPlan, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, which: str
) -> None:
    (tmp_path / prefreeze.MANIFEST_NAME).write_text("invented seal; do not read")

    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("held-out read/network occurred before seal rejection")

    monkeypatch.setattr(prefreeze, "_fetch_allocated_source", forbidden)
    monkeypatch.setattr(prefreeze, "_adapt_source_room", forbidden)
    with pytest.raises(PermissionError, match="sealed"):
        if which == "fetch":
            prefreeze.fetch_prefreeze_source(
                plan.source_split.held_out[0], "boxes.npz", tmp_path, plan.source_split
            )
        else:
            prefreeze.adapt_prefreeze_source(
                plan.source_split.held_out[0], tmp_path, plan.source_split
            )


def test_dev_and_unallocated_sources_reject_before_read(
    plan: prefreeze.PreparationPlan, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("unallocated source was read")

    monkeypatch.setattr(prefreeze, "_fetch_allocated_source", forbidden)
    monkeypatch.setattr(prefreeze, "_adapt_source_room", forbidden)
    for source in (plan.source_split.dev[0], "gen999999_Bedroom-999999"):
        with pytest.raises(PermissionError):
            prefreeze.fetch_prefreeze_source(source, "boxes.npz", tmp_path, plan.source_split)
        with pytest.raises(PermissionError):
            prefreeze.adapt_prefreeze_source(source, tmp_path, plan.source_split)
    with pytest.raises(ValueError, match="only allocated development"):
        fetch_source(plan.source_split.held_out[0], "boxes.npz", tmp_path, plan.source_split)


def test_symlink_and_ancestor_seals_reject(plan: prefreeze.PreparationPlan, tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    link = tmp_path / "link"
    try:
        link.symlink_to(target, target_is_directory=True)
    except OSError as exc:
        if getattr(exc, "winerror", None) == 1314:
            pytest.skip("Windows symlink privilege unavailable")
        raise
    with pytest.raises(PermissionError, match="symlink"):
        prefreeze.require_unsealed(link / "staging")


def test_ancestor_seal_rejects(tmp_path: Path) -> None:
    target = tmp_path / "target"
    target.mkdir()
    (target / prefreeze.MANIFEST_NAME).write_text("invented")
    with pytest.raises(PermissionError, match="sealed"):
        prefreeze.require_unsealed(target / "nested")


def test_sibling_private_seal_rejects_before_new_preparation(tmp_path: Path) -> None:
    private = tmp_path / "docs" / "private"
    (private / "final").mkdir(parents=True)
    (private / "final" / prefreeze.MANIFEST_NAME).write_text("invented seal")
    with pytest.raises(PermissionError, match="already sealed"):
        prefreeze.require_unsealed(private / "new-staging")


def test_cached_source_symlink_rejects_before_read(
    plan: prefreeze.PreparationPlan, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = plan.source_split.held_out[0]
    archive = tmp_path / "raw" / source / "boxes.npz"
    archive.parent.mkdir(parents=True)
    target = tmp_path / "outside.npz"
    target.write_bytes(b"invented bytes; must not be read")
    try:
        archive.symlink_to(target)
    except OSError as exc:
        if getattr(exc, "winerror", None) == 1314:
            pytest.skip("Windows symlink privilege unavailable")
        raise

    def forbidden(*args: object, **kwargs: object) -> None:
        pytest.fail("cached archive symlink was opened")

    monkeypatch.setattr(Path, "read_bytes", forbidden)
    with pytest.raises(ValueError, match="symlinks"):
        prefreeze.fetch_prefreeze_source(source, "boxes.npz", tmp_path, plan.source_split)


def test_all_authored_coverage_recipes_are_reproducible_shared_rooms(
    plan: prefreeze.PreparationPlan,
) -> None:
    records = []
    for recipe in plan.recipes:
        source = invented_source(recipe.source_id)
        record = prefreeze.augment(source, recipe)
        assert record.model_dump() == prefreeze.augment(source, recipe).model_dump()
        assert record.source.room == source.room
        assert record.expected_feasibility == "unknown"
        assert record.human_review == "pending"
        assert bool(record.authored_changes) == (recipe.shape != "original")
        Room.model_validate(record.room.model_dump())
        records.append(record)
    summary = prefreeze.coverage(records)
    assert summary["strata"] == {"common": 12, "varied": 10, "boundary": 8}
    assert set(summary["area_bands_m2"]) == {"<10", "10-<16", "16-24", ">24"}
    assert summary["shapes"]["triangle"] == summary["shapes"]["trapezoid"] == 1
    assert summary["features"]["aspect_ratio_ge_1.8"] >= 2
    assert {r.recipe.neck_cm for r in records if r.recipe.neck_cm} == {59, 60, 61}
    assert {r.recipe.headroom_cm for r in records if r.recipe.headroom_cm} == {199, 200, 201}


def test_prefreeze_adapter_checks_original_identity_and_records_exact_hashes(
    plan: prefreeze.PreparationPlan,
    tmp_path: Path,
) -> None:
    source = plan.source_split.held_out[0]
    root = tmp_path / "raw" / source
    root.mkdir(parents=True)
    labels = np.zeros((1, len(CLASS_NAMES) + 2))
    labels[0, CLASS_NAMES.index("chair")] = 1
    np.savez(
        root / "boxes.npz",
        scene_uid=np.array(source),
        floor_plan_vertices=np.array(
            [[-2.0, 0, -2.0], [2.0, 0, -2.0], [2.0, 0, 2.0], [-2.0, 0, 2.0]]
        ),
        ceiling_height=np.array(2.75),
        door_centre=np.array([-2.0, 0.0]),
        door_width=np.array(0.8),
        class_labels=labels,
        translations=np.array([[0.0, 0.5, 0.0]]),
        sizes=np.array([[0.2, 0.5, 0.2]]),
        angles=np.array([[0.0]]),
        jids=np.array(["invented_asset"]),
    )
    np.savez(
        root / "shell.npz",
        window_count=np.array(0),
        windows=np.empty((0, 3)),
        window_sill=np.array(0.9),
    )
    record = prefreeze.adapt_prefreeze_source(source, tmp_path, plan.source_split)
    assert record.source_hashes["boxes.npz"] == prefreeze.sha256((root / "boxes.npz").read_bytes())
    assert record.source_items[0].asset_id == "invented_asset"
    assert record.partition == "held_out"


def test_actual_catalogue_contexts_are_schema_valid_without_any_solver_call(
    plan: prefreeze.PreparationPlan,
) -> None:
    root = Path(__file__).resolve().parents[2]
    catalogue = CatalogueFile.model_validate_json(
        (root / "data/catalogue/expanded-beta-catalogue.json").read_bytes()
    )
    assessed = validate_catalogue(
        catalogue,
        postal_code="80331",
        as_of=datetime.fromisoformat("2026-12-03T10:00:00+00:00"),
        fulfilment_mode="self_transport",
        bed_access_profile="single_left",
    )
    # Only invented geometry. Catalogue facts are public reviewed data, not held-out cases.
    recipe = plan.recipes[-1]
    record = prefreeze.augment(invented_source(recipe.source_id), recipe)
    expected = prefreeze.prepare_requests(record, catalogue, assessed)
    prefreeze.validate_request_contexts(record.room, expected)
    assert expected["version"] == "engine-room-expectations-1"
    assert [r["budget_cents"] for r in expected["requests"]] == [25000, 50000, 90000]
    for request in expected["requests"]:
        selection = Plan.model_validate(request["selection"])
        context = VerificationContext.model_validate(request["context"])
        assert selection.budget_cents == context.budget_cents == request["budget_cents"]
        assert selection.catalogue_snapshot == context.catalogue_snapshot == assessed.snapshot_id
        assert not selection.placements and selection.verification is None
        assert request["acceptable_outcomes"] is None
        assert context.pinned_product_ids["selection_1"] == selection.items[1].product_id
        assert context.products[selection.items[0].product_id] == selection.items[0].snapshot
        assert context.access_sides["selection_0"] == ["left"]
        assert "owned_selection" in context.required_item_ids
        assert selection.delivery.fulfilment_mode == "self_transport"
        assert selection.total_cents() == sum(
            i.snapshot.price_cents for i in selection.items if i.source == "catalogue"
        )


@pytest.mark.parametrize("mutation", ["room", "budget", "pins", "access", "truth", "product"])
def test_preparation_contract_rejects_changed_authority(
    plan: prefreeze.PreparationPlan,
    mutation: str,
) -> None:
    catalogue = CatalogueFile.model_validate_json(
        (
            Path(__file__).resolve().parents[2] / "data/catalogue/expanded-beta-catalogue.json"
        ).read_bytes()
    )
    assessed = validate_catalogue(
        catalogue,
        postal_code="80331",
        as_of=datetime.fromisoformat("2026-12-03T10:00:00+00:00"),
        fulfilment_mode="self_transport",
        bed_access_profile="single_left",
    )
    recipe = plan.recipes[-1]
    record = prefreeze.augment(invented_source(recipe.source_id), recipe)
    expected = prefreeze.prepare_requests(record, catalogue, assessed)
    request = expected["requests"][0]
    if mutation == "room":
        request["selection"]["room_revision"] += 1
    elif mutation == "budget":
        request["budget_cents"] += 1
    elif mutation == "pins":
        request["selection"]["items"][1]["pinned"] = False
    elif mutation == "access":
        request["context"]["access_sides"].pop("owned_selection")
    elif mutation == "truth":
        request["acceptable_outcomes"] = ["found"]
    else:
        request["selection"]["items"][0]["snapshot"]["w_cm"] += 1
    with pytest.raises(ValueError):
        prefreeze.validate_request_contexts(record.room, expected)
