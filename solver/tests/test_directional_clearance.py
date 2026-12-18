"""Authored side-specific operation boundaries; no retailer assumptions or held-out data."""

from __future__ import annotations

import hashlib
import json

import pytest
from ortools.sat.python import cp_model

from roomcraft_schema import (
    DoorOpening,
    ItemPlacement,
    KeepFreeZone,
    Obstacle,
    OwnedItem,
    OwnedRef,
    Placement,
    Plan,
    Room,
    SlopedZone,
    SolveLimits,
    VerificationContext,
    WallAnchoring,
    WallAnchorPermission,
    WindowOpening,
    compute_input_hash,
)
from roomcraft_solver.checker import context_hash, preview_placement, report_is_current, verify_plan
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.placement_model import PlacementModel

SIDES = ("front", "left", "back", "right")
OPPOSITE = {"front": "back", "back": "front", "left": "right", "right": "left"}


def _configure(
    plan: Plan, context: VerificationContext, side: str, amount: int = 20, height: int = 75
) -> None:
    values = {side + "_clearance_cm": 0 for side in SIDES}
    values.update({side + "_clearance_cm": amount, "w_cm": 50, "d_cm": 30, "height_cm": height})
    product = context.products["test_product"].model_copy(update=values)
    context.products["test_product"] = product
    plan.items[0].snapshot = product.model_copy(deep=True)
    context.policy.walkway_width_cm = 10
    context.access_sides["cabinet"] = [side]


def _pose(plan: Plan, context: VerificationContext, x: int, y: int, rotation: int) -> None:
    pose = ItemPlacement(item="cabinet", x_cm=x, y_cm=y, rotation=rotation)
    plan.placements = [pose]
    plan.items[0].pinned = True
    context.pinned_placements = [pose]
    context.pinned_product_ids = {"cabinet": "test_product"}


def _extents(rotation: int) -> tuple[int, int]:
    return (30, 50) if rotation in (90, 270) else (50, 30)


def _assert_agree(room: Room, plan: Plan, context: VerificationContext, valid: bool) -> None:
    report = verify_plan(room, plan, context)
    assert not report.input_issues, report
    assert report.passed == valid, report
    model = PlacementModel(room, plan, context)
    assert not model.model.validate()
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 2
    solver.parameters.num_search_workers = 1
    assert solver.solve(model.model) in (
        (cp_model.OPTIMAL, cp_model.FEASIBLE) if valid else (cp_model.INFEASIBLE,)
    )
    if not valid:
        assert "CLEARANCE_BLOCKED" in {v.code for v in report.violations}


@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("overrun", [0, 1])
@pytest.mark.parametrize("owned", [False, True])
def test_every_local_operating_side_respects_room_boundary(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    side: str,
    rotation: int,
    overrun: int,
    owned: bool,
) -> None:
    _configure(plan, context, side)
    w, d = _extents(rotation)
    direction = (rotation + SIDES.index(side) * 90) % 360
    x, y = {
        0: (100, 300 - d - 20 + overrun),
        90: (20 - overrun, 100),
        180: (100, 20 - overrun),
        270: (300 - w - 20 + overrun, 100),
    }[direction]
    _pose(plan, context, x, y, rotation)
    if owned:
        data = context.products["test_product"]
        room.owned_items = [
            OwnedItem(
                id="owned_item",
                label="Authored owned item",
                w_cm=data.w_cm,
                d_cm=data.d_cm,
                height_cm=data.height_cm,
                mode="fixed",
                placement=Placement(x_cm=x, y_cm=y, rotation=rotation),
                **{name + "_clearance_cm": getattr(data, name + "_clearance_cm") for name in SIDES},
            )
        ]
        plan.items = [OwnedRef(id="cabinet", source="owned", owned_item_id="owned_item")]
        context.pinned_placements = []
        context.pinned_product_ids = {}
    _assert_agree(room, plan, context, overrun == 0)


@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("overrun", [0, 1])
def test_every_operating_side_requires_full_height_below_slopes(
    room: Room, plan: Plan, context: VerificationContext, side: str, rotation: int, overrun: int
) -> None:
    _configure(plan, context, side, amount=50, height=200)
    w, d = _extents(rotation)
    direction = (rotation + SIDES.index(side) * 90) % 360
    wall, x, y = {
        0: (2, 100, 130 - d + overrun),
        90: (3, 170 - overrun, 100),
        180: (0, 100, 170 - overrun),
        270: (1, 130 - w + overrun, 100),
    }[direction]
    room.sloped_zones = [SlopedZone(id="roof", wall=wall, low_height_cm=100, full_height_at_cm=180)]
    _pose(plan, context, x, y, rotation)
    _assert_agree(room, plan, context, overrun == 0)
    if overrun:
        report = verify_plan(room, plan, context)
        assert [(v.code, v.target, v.amount_cm) for v in report.violations] == [
            ("CLEARANCE_BLOCKED", "roof", 1)
        ]


@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("overlap", [0, 1])
@pytest.mark.parametrize("kind", ["pillar", "radiator", "owned"])
def test_side_clearances_avoid_obstacles_radiators_and_other_bodies(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    side: str,
    rotation: int,
    overlap: int,
    kind: str,
) -> None:
    _configure(plan, context, side)
    _pose(plan, context, 100, 100, rotation)
    w, d = _extents(rotation)
    direction = (rotation + SIDES.index(side) * 90) % 360
    margin = 10 if kind == "radiator" else 0
    x, y = {
        0: (110, 100 + d + 20 + margin - overlap),
        90: (70 - margin + overlap, 105),
        180: (110, 70 - margin + overlap),
        270: (100 + w + 20 + margin - overlap, 105),
    }[direction]
    if kind == "owned":
        room.owned_items = [
            OwnedItem(
                id="owned_block",
                label="Authored blocker",
                w_cm=10,
                d_cm=10,
                height_cm=50,
                mode="fixed",
                placement=Placement(x_cm=x, y_cm=y, rotation=0),
            )
        ]
        plan.items.append(OwnedRef(id="block", source="owned", owned_item_id="owned_block"))
        plan.placements.append(ItemPlacement(item="block", x_cm=x, y_cm=y, rotation=0))
        context.access_sides["block"] = ["front"]
    else:
        room.obstacles = [
            Obstacle(id="block", kind=kind, x_cm=x, y_cm=y, w_cm=10, d_cm=10, height_cm=50)
        ]
    _assert_agree(room, plan, context, overlap == 0)


@pytest.mark.parametrize("side", SIDES)
@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("overlap", [0, 1])
@pytest.mark.parametrize("kind", ["door", "window"])
def test_operating_sides_cannot_enter_opening_reservations(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    side: str,
    rotation: int,
    overlap: int,
    kind: str,
) -> None:
    _configure(plan, context, side)
    w, d = _extents(rotation)
    direction = (rotation + SIDES.index(side) * 90) % 360
    reserve = 80 if kind == "door" else 60
    wall, x, y, offset = {
        0: (2, 100, 300 - reserve - d - 20 + overlap, 120),
        90: (3, reserve + 20 - overlap, 100, 120),
        180: (0, 100, reserve + 20 - overlap, 100),
        270: (1, 300 - reserve - w - 20 + overlap, 100, 100),
    }[direction]
    if kind == "door" and direction in (0, 90):
        # Align the hinge with the operating envelope so 1 cm reaches the actual arc.
        offset = 175
    opening = (
        DoorOpening(
            id="operation_opening",
            kind="door",
            wall=wall,
            offset_cm=offset,
            width_cm=80,
            hinge="start",
            swing="inward",
        )
        if kind == "door"
        else WindowOpening(
            id="operation_opening",
            kind="window",
            wall=wall,
            offset_cm=offset,
            width_cm=80,
            sill_height_cm=74,
        )
    )
    room.openings.append(opening)
    _pose(plan, context, x, y, rotation)
    _assert_agree(room, plan, context, overlap == 0)
    if overlap:
        report = verify_plan(room, plan, context)
        assert [(v.code, v.target) for v in report.violations] == [
            ("CLEARANCE_BLOCKED", "operation_opening")
        ]


def test_window_sill_boundary_and_outward_door_retain_existing_exemptions(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _configure(plan, context, "back")
    _pose(plan, context, 100, 70, 0)
    room.openings.append(
        WindowOpening(
            id="window", kind="window", wall=0, offset_cm=100, width_cm=80, sill_height_cm=75
        )
    )
    _assert_agree(room, plan, context, True)
    room.openings[-1] = DoorOpening(
        id="outward",
        kind="door",
        wall=0,
        offset_cm=100,
        width_cm=80,
        hinge="start",
        swing="outward",
    )
    _assert_agree(room, plan, context, True)


def test_keep_free_zone_can_still_overlap_operation_and_walkway(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _configure(plan, context, "back")
    _pose(plan, context, 100, 100, 0)
    room.keep_free_zones = [KeepFreeZone(id="reserve", x_cm=100, y_cm=80, w_cm=50, d_cm=20)]
    _assert_agree(room, plan, context, True)


def test_distinct_items_operating_rectangles_may_overlap(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _configure(plan, context, "front")
    _pose(plan, context, 100, 100, 0)
    room.owned_items = [
        OwnedItem(
            id="owned",
            label="Authored chair",
            w_cm=50,
            d_cm=30,
            height_cm=75,
            back_clearance_cm=20,
            mode="fixed",
            placement=Placement(x_cm=100, y_cm=150, rotation=0),
        )
    ]
    plan.items.append(OwnedRef(id="second", source="owned", owned_item_id="owned"))
    plan.placements.append(ItemPlacement(item="second", x_cm=100, y_cm=150, rotation=0))
    context.access_sides["second"] = ["back"]
    _assert_agree(room, plan, context, True)


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("amount", [0, 1])
def test_own_operating_side_cannot_overlap_anchor_gap(
    room: Room, plan: Plan, context: VerificationContext, rotation: int, amount: int
) -> None:
    _configure(plan, context, "back", amount=amount)
    context.access_sides["cabinet"] = ["front"]
    product = context.products["test_product"]
    product.wall_anchoring = WallAnchoring(
        side="back", min_gap_cm=20, max_gap_cm=20, clearance_above_cm=0
    )
    plan.items[0].snapshot = product.model_copy(deep=True)
    w, d = _extents(rotation)
    wall, x, y, span = {
        0: (0, 100, 20, w),
        90: (1, 300 - w - 20, 100, d),
        180: (2, 200 - w, 300 - d - 20, w),
        270: (3, 20, 200 - d, d),
    }[rotation]
    room.wall_anchor_permissions = [
        WallAnchorPermission(
            id="permission",
            wall=wall,
            offset_cm=100,
            width_cm=span,
            product_id="test_product",
            permission_confirmed=True,
            suitability_confirmed=True,
        )
    ]
    _pose(plan, context, x, y, rotation)
    _assert_agree(room, plan, context, amount == 0)


def test_owned_back_clearance_and_drag_preserve_true_front_and_original_plan(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    room.owned_items = [
        OwnedItem(
            id="chair",
            label="Authored owned chair",
            w_cm=50,
            d_cm=30,
            height_cm=75,
            back_clearance_cm=40,
            mode="place_anywhere",
        )
    ]
    plan.items = [OwnedRef(id="cabinet", source="owned", owned_item_id="chair")]
    plan.placements = [ItemPlacement(item="cabinet", x_cm=100, y_cm=40, rotation=0)]
    accepted = verify_plan(room, plan, context)
    assert accepted.passed
    before = plan.model_dump_json()
    candidate, report = preview_placement(
        room, plan, context, ItemPlacement(item="cabinet", x_cm=100, y_cm=39, rotation=0)
    )
    assert not report.passed
    assert {v.code for v in report.violations} == {"CLEARANCE_BLOCKED"}
    assert plan.model_dump_json() == before
    assert candidate.placements[0].rotation == 0
    assert not report_is_current(accepted, room, candidate, context)
    original_hash = compute_input_hash(plan, room)
    room.owned_items[0].back_clearance_cm = 41
    assert compute_input_hash(plan, room) != original_hash


def test_directional_changes_invalidate_context_and_product_identity(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    report = verify_plan(room, plan, context)
    before = context_hash(context)
    context.products["test_product"].back_clearance_cm = 40
    assert context_hash(context) != before
    assert not report_is_current(report, room, plan, context)
    mismatch = verify_plan(room, plan, context)
    assert "PRODUCT_CHANGED" in {issue.code for issue in mismatch.input_issues}
    legacy = report.model_copy(update={"checker_version": "independent-0.6.0"})
    context.products["test_product"].back_clearance_cm = 0
    assert not report_is_current(legacy, room, plan, context)


def test_zero_directional_fields_preserve_legacy_context_identity(
    context: VerificationContext,
) -> None:
    raw = context.model_dump(mode="json", exclude={"feng_shui"})
    del raw["policy"]["standing_headroom_cm"]  # Absent from historical policy payloads.
    for product in raw["products"].values():
        for side in ("left", "back", "right"):
            del product[side + "_clearance_cm"]
    legacy = (
        "sha256:"
        + hashlib.sha256(
            json.dumps(raw, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest()
    )
    assert context_hash(context) == legacy


def test_solver_preflight_accounts_for_opposite_sides_together(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _configure(plan, context, "back", amount=130)
    context.products["test_product"].front_clearance_cm = 141
    plan.items[0].snapshot = context.products["test_product"].model_copy(deep=True)
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=2, max_candidates=20))
    assert result.status == "infeasible"
    assert result.plan is None


@pytest.mark.parametrize("overrun", [0, 1])
def test_back_operation_respects_concave_missing_corner(
    room: Room, plan: Plan, context: VerificationContext, overrun: int
) -> None:
    from roomcraft_schema import Point

    room.outline = [
        Point(x_cm=x, y_cm=y)
        for x, y in [(0, 0), (300, 0), (300, 150), (150, 150), (150, 300), (0, 300)]
    ]
    room.openings[0].wall = 5
    _configure(plan, context, "back", amount=20 + overrun)
    _pose(plan, context, 120, 100, 180)
    _assert_agree(room, plan, context, overrun == 0)


@pytest.mark.parametrize("overlap", [0, 1])
def test_back_operation_avoids_other_items_full_anchor_envelope(
    room: Room, plan: Plan, context: VerificationContext, overlap: int
) -> None:
    _configure(plan, context, "back")
    _pose(plan, context, 250, 130 - overlap, 0)
    room.owned_items = [
        OwnedItem(
            id="anchored",
            label="Authored anchored item",
            w_cm=50,
            d_cm=30,
            height_cm=75,
            mode="fixed",
            placement=Placement(x_cm=200, y_cm=80, rotation=0),
            wall_anchoring=WallAnchoring(
                side="right", min_gap_cm=50, max_gap_cm=50, clearance_above_cm=0
            ),
        )
    ]
    room.wall_anchor_permissions = [
        WallAnchorPermission(
            id="permission",
            wall=1,
            offset_cm=80,
            width_cm=30,
            owned_item_id="anchored",
            permission_confirmed=True,
            suitability_confirmed=True,
        )
    ]
    plan.items.append(OwnedRef(id="second", source="owned", owned_item_id="anchored"))
    plan.placements.append(ItemPlacement(item="second", x_cm=200, y_cm=80, rotation=0))
    context.access_sides["second"] = ["front"]
    _assert_agree(room, plan, context, overlap == 0)


def test_multiple_directional_strips_do_not_invent_diagonal_corner_space(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _configure(plan, context, "back")
    context.products["test_product"].left_clearance_cm = 20
    plan.items[0].snapshot = context.products["test_product"].model_copy(deep=True)
    _pose(plan, context, 100, 100, 0)
    room.obstacles = [
        Obstacle(id="diagonal", kind="pillar", x_cm=80, y_cm=80, w_cm=20, d_cm=20, height_cm=100)
    ]
    _assert_agree(room, plan, context, True)


def test_solver_places_back_pullback_without_changing_the_true_front(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _configure(plan, context, "back", amount=40)
    context.policy.allowed_rotations = [0]
    context.access_sides["cabinet"] = ["front"]
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=2, max_candidates=20))
    assert result.status == "verified", result
    pose = result.plan.placements[0]
    assert pose.rotation == 0
    assert pose.y_cm >= 40
    assert result.plan.items[0].snapshot.back_clearance_cm == 40
    assert result.plan.items[0].snapshot.front_clearance_cm == 0
    assert verify_plan(room, result.plan, context).passed
