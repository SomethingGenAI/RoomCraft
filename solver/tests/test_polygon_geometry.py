"""Independent authored diagonal geometry cases, outside all evaluation splits."""

from fractions import Fraction

import pytest
from ortools.sat.python import cp_model

from roomcraft_schema import (
    DoorOpening,
    FengShuiBed,
    FengShuiConfig,
    ItemPlacement,
    Plan,
    Point,
    Room,
    SlopedZone,
    SolveLimits,
    VerificationContext,
    WindowOpening,
)
from roomcraft_solver.checker import _headroom_deficits, _inside, preview_placement, verify_plan
from roomcraft_solver.checker_polygon import compare_root_product, opening_overlaps
from roomcraft_solver.feng_shui import score_feng_shui
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.placement_model import PlacementModel
from roomcraft_solver.placement_polygon import PolygonPlacement


def _outline(room: Room, vertices: list[tuple[int, int]]) -> None:
    room.outline = [Point(x_cm=x, y_cm=y) for x, y in vertices]
    room.openings = [
        DoorOpening(
            id="entry",
            kind="door",
            wall=0,
            offset_cm=10,
            width_cm=90,
            hinge="start",
            swing="outward",
        )
    ]
    Room.model_validate(room.model_dump())


def _possible(model: cp_model.CpModel) -> bool:
    assert not model.validate()
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 2
    solver.parameters.num_search_workers = 1
    status = solver.solve(model)
    assert status in (cp_model.OPTIMAL, cp_model.FEASIBLE, cp_model.INFEASIBLE)
    return status != cp_model.INFEASIBLE


@pytest.mark.parametrize(
    "value,squared,other,expected",
    [
        (0, 2, 0, 0),
        (1, 2, 1, 1),
        (1, 2, 2, -1),
        (2, 25, 10, 0),
        (-2, 25, -10, 0),
        (-1, 2, -1, -1),
        (-1, 2, -2, 1),
        (-1, 2, 0, -1),
        (0, 2, -1, 1),
        (1, 2, -1, 1),
        (Fraction(1, 2), 4, 1, 0),
    ],
)
def test_exact_radical_comparison(
    value: int | Fraction, squared: int, other: int, expected: int
) -> None:
    assert compare_root_product(value, squared, other) == expected


@pytest.mark.parametrize(
    "vertices,rect,expected",
    [
        ([(0, 0), (300, 0), (0, 300)], (100, 100, 150, 150), True),
        ([(0, 0), (300, 0), (0, 300)], (101, 100, 151, 150), False),
        ([(0, 0), (400, 0), (300, 300), (100, 300)], (50, 100, 100, 150), True),
        ([(0, 0), (400, 0), (300, 300), (100, 300)], (49, 100, 99, 150), False),
        ([(200, 0), (400, 200), (200, 400), (0, 200)], (50, 150, 100, 200), True),
        ([(200, 0), (400, 200), (200, 400), (0, 200)], (49, 150, 99, 200), False),
        # A narrow notch crosses the box, although its centre and four corners are inside.
        (
            [(0, 0), (400, 0), (400, 400), (310, 400), (300, 200), (290, 400), (0, 400)],
            (200, 250, 350, 300),
            False,
        ),
        (
            [(0, 0), (400, 0), (400, 400), (310, 400), (300, 200), (290, 400), (0, 400)],
            (200, 250, 290, 300),
            True,
        ),
        # Collinear nonadjacent vertices exercise ear clipping without redundant corners.
        (
            [(0, 0), (300, 0), (300, 300), (200, 200), (100, 300), (0, 300)],
            (50, 50, 100, 100),
            True,
        ),
    ],
)
def test_containment_solver_schema_and_checker_agree(
    room: Room, vertices: list[tuple[int, int]], rect: tuple[int, int, int, int], expected: bool
) -> None:
    _outline(room, vertices)
    x0, y0, x1, y1 = rect
    assert room.contains_rect(x0, y0, x1 - x0, y1 - y0) == expected
    assert _inside(room, rect) == expected
    model = cp_model.CpModel()
    PolygonPlacement(model, room).contain(rect)
    assert _possible(model) == expected
    doubled = cp_model.CpModel()
    PolygonPlacement(doubled, room).contain(tuple(2 * edge for edge in rect), scale=2)
    assert _possible(doubled) == expected


@pytest.mark.parametrize(
    "width,rect,overlap",
    [
        # 3-4-5 diagonal: tangent(-.6,.8), inward(-.8,-.6).
        (100, (150, 80, 160, 90), True),
        (100, (85, 20, 90, 25), False),  # Within AABB, outside the actual opening.
        (100, (240, 0, 250, 10), False),
        (100, (150, 11, 160, 21), True),
        (100, (150, 10, 160, 20), False),  # Exact contact at (160,20), no overlap.
    ],
)
def test_true_wall_aligned_reservation(
    room: Room, width: int, rect: tuple[int, int, int, int], overlap: bool
) -> None:
    _outline(room, [(0, 0), (300, 0), (0, 400)])
    assert opening_overlaps(room, rect, 1, 100, width, 100) == overlap
    model = cp_model.CpModel()
    PolygonPlacement(model, room).exclude_opening(rect, 1, 100, width, 100)
    assert _possible(model) != overlap


@pytest.mark.parametrize(
    "rect", [(x, y, x + 10, y + 10) for x in (70, 110, 150, 190) for y in (10, 70, 110, 170)]
)
def test_irrational_opening_solver_matches_independent_exact_check(
    room: Room, rect: tuple[int, int, int, int]
) -> None:
    _outline(room, [(0, 0), (300, 0), (0, 300)])
    model = cp_model.CpModel()
    PolygonPlacement(model, room).exclude_opening(rect, 1, 77, 103, 61)
    assert _possible(model) != opening_overlaps(room, rect, 1, 77, 103, 61)


def _pin(plan: Plan, context: VerificationContext, x: int, y: int) -> None:
    pose = ItemPlacement(item="cabinet", x_cm=x, y_cm=y, rotation=0)
    plan.placements = [pose]
    plan.items[0].pinned = True
    context.pinned_placements = [pose]
    context.pinned_product_ids = {"cabinet": "test_product"}


@pytest.mark.parametrize(
    "opening,sill,clearance,blocked",
    [
        ("inward", 0, 0, True),
        ("outward", 0, 0, False),
        ("window", 74, 0, True),
        ("window", 75, 0, False),
        ("inward", 0, 40, True),
    ],
)
def test_diagonal_opening_body_and_operation_checks(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    opening: str,
    sill: int,
    clearance: int,
    blocked: bool,
) -> None:
    _outline(room, [(0, 0), (300, 0), (0, 400)])
    snapshot = context.products["test_product"].model_copy(
        update=dict(w_cm=10, d_cm=10, front_clearance_cm=clearance)
    )
    context.products["test_product"] = plan.items[0].snapshot = snapshot
    if opening == "window":
        room.openings.append(
            WindowOpening(
                id="diagonal",
                kind="window",
                wall=1,
                offset_cm=100,
                width_cm=100,
                sill_height_cm=sill,
            )
        )
    else:
        room.openings.append(
            DoorOpening(
                id="diagonal",
                kind="door",
                wall=1,
                offset_cm=100,
                width_cm=100,
                hinge="start",
                swing=opening,
            )
        )
    _pin(plan, context, 150, 0 if clearance else 80)
    context.policy.walkway_width_cm = 1
    assert _possible(PlacementModel(room, plan, context).model) != blocked
    report = verify_plan(room, plan, context)
    actual = [v for v in report.violations if v.target == "diagonal"]
    assert bool(actual) == blocked
    if blocked:
        assert actual[0].code == (
            "CLEARANCE_BLOCKED"
            if clearance
            else "WINDOW_BLOCKED"
            if opening == "window"
            else "DOOR_SWING_BLOCKED"
        )
        assert actual[0].amount_cm is None


def test_diagonal_swing_rejects_a_pose_between_the_inscribed_strips(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _outline(room, [(0, 0), (300, 0), (0, 400)])
    room.openings.append(
        DoorOpening(
            id="diagonal",
            kind="door",
            wall=1,
            offset_cm=100,
            width_cm=100,
            hinge="start",
            swing="inward",
        )
    )
    product = context.products["test_product"]
    product.w_cm = product.d_cm = 5
    product.front_clearance_cm = 0
    plan.items[0].snapshot = product.model_copy(deep=True)
    context.policy.require_walkway = False
    context.policy.allowed_rotations = [0]

    previous = plan.placements[0]
    previous.x_cm, previous.y_cm = 136, 90
    assert [v.code for v in verify_plan(room, plan, context).violations] == ["DOOR_SWING_BLOCKED"]

    result = solve_layout(
        room,
        plan,
        context,
        SolveLimits(time_limit_s=2, max_candidates=20),
        previous_placements=[previous],
    )
    assert result.status == "verified", result.reason
    assert result.candidate_rejection_codes == {"DOOR_SWING_BLOCKED": 1}
    assert result.plan.placements != [previous]


@pytest.mark.parametrize("width,expected", [(100, True), (84, False)])
def test_diagonal_entry_projects_whole_walkway_square(
    room: Room, plan: Plan, context: VerificationContext, width: int, expected: bool
) -> None:
    _outline(room, [(0, 0), (300, 0), (0, 300)])
    room.openings = [
        DoorOpening(
            id="entry",
            kind="door",
            wall=1,
            offset_cm=100,
            width_cm=width,
            hinge="start",
            swing="outward",
        )
    ]
    _pin(plan, context, 20, 20)
    report = verify_plan(room, plan, context)
    assert report.passed == expected, report
    if not expected:
        assert [v.code for v in report.violations] == ["NO_WALKWAY"]


def test_polygon_solve_drag_budget_and_advisory(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _outline(room, [(0, 0), (300, 0), (0, 300)])
    before = plan.model_dump()
    context.feng_shui = FengShuiConfig(
        beds=[
            FengShuiBed(
                item_id="cabinet",
                product_id="test_product",
                catalogue_snapshot=context.catalogue_snapshot,
                headboard_side="back",
                semantics_confirmed=True,
            )
        ]
    )
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=20))
    assert result.status == "verified", result
    assert plan.model_dump() == before
    report = verify_plan(room, result.plan, context)
    assert report.passed
    advisory = score_feng_shui(room, result.plan, context, report)
    assert all(rule.status == "not_assessed" for rule in advisory.rules)
    accepted = result.plan.model_dump()
    _, preview = preview_placement(
        room, result.plan, context, ItemPlacement(item="cabinet", x_cm=200, y_cm=200, rotation=0)
    )
    assert not preview.passed
    assert any(v.code == "OUT_OF_ROOM" for v in preview.violations)
    assert result.plan.model_dump() == accepted
    context.budget_cents = plan.budget_cents = 10999
    failure = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=20))
    assert failure.status == "infeasible" and failure.plan is None
    assert any(v.code == "OVER_BUDGET" for v in failure.report.violations)


@pytest.mark.parametrize("y,valid", [(100, True), (99, False)])
def test_axis_roof_in_diagonal_room(
    room: Room, plan: Plan, context: VerificationContext, y: int, valid: bool
) -> None:
    _outline(room, [(0, 0), (400, 0), (0, 400)])
    room.sloped_zones = [SlopedZone(id="roof", wall=0, low_height_cm=100, full_height_at_cm=150)]
    snapshot = context.products["test_product"].model_copy(update=dict(height_cm=200))
    context.products["test_product"] = plan.items[0].snapshot = snapshot
    _pin(plan, context, 50, y)
    assert _possible(PlacementModel(room, plan, context).model) == valid
    report = verify_plan(room, plan, context)
    assert (not any(v.code == "CEILING_TOO_LOW" for v in report.violations)) == valid


def test_fractional_sweep_roof_deficit_not_truncated(room: Room) -> None:
    room.sloped_zones = [SlopedZone(id="roof", wall=0, low_height_cm=100, full_height_at_cm=150)]
    assert _headroom_deficits(room, (10, Fraction(299, 3), 80, 120), 200) == [("roof", 1)]
    assert _headroom_deficits(room, (10, 100, 80, 120), 200) == []


@pytest.mark.parametrize("width,expected", [(84, True), (83, False)])
def test_rational_diagonal_entry_exact_projected_width(
    room: Room, plan: Plan, context: VerificationContext, width: int, expected: bool
) -> None:
    _outline(room, [(0, 0), (300, 0), (0, 400)])
    room.openings = [
        DoorOpening(
            id="entry",
            kind="door",
            wall=1,
            offset_cm=52,
            width_cm=width,
            hinge="start",
            swing="outward",
        )
    ]
    _pin(plan, context, 20, 20)
    report = verify_plan(room, plan, context)
    assert report.passed == expected, report


def test_diagonal_entry_thin_barrier_cannot_be_crossed(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    from roomcraft_schema import Obstacle

    _outline(room, [(0, 0), (300, 0), (0, 400)])
    room.openings = [
        DoorOpening(
            id="entry",
            kind="door",
            wall=1,
            offset_cm=52,
            width_cm=100,
            hinge="start",
            swing="outward",
        )
    ]
    _pin(plan, context, 20, 20)
    assert verify_plan(room, plan, context).passed
    # A 1 cm divider lies between grid columns, reaching within 2 cm of the diagonal wall.
    # No 60 cm route goes around its end; checking only grid points would miss its width.
    room.obstacles = [
        Obstacle(id="thin", kind="pillar", x_cm=102, y_cm=0, w_cm=1, d_cm=261, height_cm=250)
    ]
    report = verify_plan(room, plan, context)
    assert [v.code for v in report.violations] == ["NO_WALKWAY"]


def test_diagonal_entrance_standing_roof_rejects_low_sweep(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _outline(room, [(0, 0), (300, 0), (0, 400)])
    room.openings = [
        DoorOpening(
            id="entry",
            kind="door",
            wall=1,
            offset_cm=52,
            width_cm=84,
            hinge="start",
            swing="outward",
        )
    ]
    _pin(plan, context, 20, 20)
    room.sloped_zones = [SlopedZone(id="roof", wall=0, low_height_cm=100, full_height_at_cm=150)]
    assert verify_plan(room, plan, context).passed
    context.policy.standing_headroom_cm = 200
    report = verify_plan(room, plan, context)
    assert "NO_WALKWAY" in {v.code for v in report.violations}


def test_polygon_preserves_fixed_owned_and_pinned_items(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    from roomcraft_schema import OwnedItem, OwnedRef, Placement

    _outline(room, [(0, 0), (400, 0), (300, 400), (0, 400)])
    _pin(plan, context, 120, 50)
    room.owned_items = [
        OwnedItem(
            id="own",
            label="owned test",
            w_cm=40,
            d_cm=40,
            height_cm=60,
            mode="fixed",
            placement=Placement(x_cm=10, y_cm=150, rotation=0),
        )
    ]
    plan.items.append(OwnedRef(id="owned_ref", source="owned", owned_item_id="own"))
    context.access_sides["owned_ref"] = ["front"]
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=20))
    assert result.status == "verified", result
    positions = {p.item: p for p in result.plan.placements}
    assert positions["cabinet"] == context.pinned_placements[0]
    assert positions["owned_ref"] == ItemPlacement(item="owned_ref", x_cm=10, y_cm=150, rotation=0)


def _turn(x: int, y: int, rotation: int) -> tuple[int, int]:
    return {0: (x, y), 90: (400 - y, x), 180: (300 - x, 400 - y), 270: (y, 300 - x)}[rotation]


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
@pytest.mark.parametrize("blocked", [True, False])
def test_opening_normals_in_every_diagonal_direction(
    room: Room, rotation: int, blocked: bool
) -> None:
    vertices = [_turn(x, y, rotation) for x, y in [(0, 0), (300, 0), (0, 400)]]
    _outline(room, vertices)
    corners = [
        _turn(x, y, rotation) for x in (150, 160) for y in ((11, 21) if blocked else (10, 20))
    ]
    rect = (
        min(x for x, _ in corners),
        min(y for _, y in corners),
        max(x for x, _ in corners),
        max(y for _, y in corners),
    )
    assert opening_overlaps(room, rect, 1, 100, 100, 100) == blocked
    model = cp_model.CpModel()
    PolygonPlacement(model, room).exclude_opening(rect, 1, 100, 100, 100)
    assert _possible(model) != blocked


@pytest.mark.parametrize("rotation", [0, 90, 180, 270])
def test_exact_diagonal_entrance_sweep_every_direction(
    room: Room, plan: Plan, context: VerificationContext, rotation: int
) -> None:
    _outline(room, [_turn(x, y, rotation) for x, y in [(0, 0), (300, 0), (0, 400)]])
    room.openings = [
        DoorOpening(
            id="entry",
            kind="door",
            wall=1,
            offset_cm=52,
            width_cm=84,
            hinge="start",
            swing="outward",
        )
    ]
    corners = [_turn(x, y, rotation) for x in (20, 70) for y in (20, 70)]
    pose = ItemPlacement(
        item="cabinet",
        x_cm=min(x for x, _ in corners),
        y_cm=min(y for _, y in corners),
        rotation=rotation,
    )
    plan.placements = [pose]
    report = verify_plan(room, plan, context)
    assert report.passed, report


@pytest.mark.parametrize("gap,valid", [(5, True), (4, False)])
def test_axis_anchor_boundary_in_diagonal_room(
    room: Room, plan: Plan, context: VerificationContext, gap: int, valid: bool
) -> None:
    from roomcraft_schema import WallAnchoring, WallAnchorPermission

    _outline(room, [(0, 0), (400, 0), (300, 400), (0, 400)])
    room.wall_anchor_permissions = [
        WallAnchorPermission(
            id="anchor",
            wall=0,
            offset_cm=100,
            width_cm=50,
            product_id="test_product",
            permission_confirmed=True,
            suitability_confirmed=True,
        )
    ]
    snapshot = context.products["test_product"].model_copy(
        update=dict(wall_anchoring=WallAnchoring(side="back", min_gap_cm=5, max_gap_cm=10))
    )
    context.products["test_product"] = plan.items[0].snapshot = snapshot
    _pin(plan, context, 100, gap)
    assert _possible(PlacementModel(room, plan, context).model) == valid
    report = verify_plan(room, plan, context)
    assert report.passed == valid, report
