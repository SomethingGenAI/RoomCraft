"""Authored synthetic cases; these are not retailer or physical-room evidence."""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from roomcraft_schema import (
    CheckReport,
    DoorOpening,
    ItemPlacement,
    KeepFreeZone,
    Obstacle,
    OwnedItem,
    OwnedRef,
    Placement,
    Plan,
    Point,
    ProductSnapshot,
    Room,
    SlopedZone,
    SolveLimits,
    Verification,
    VerificationContext,
    WindowOpening,
    compute_input_hash,
)
from roomcraft_solver.checker import preview_placement, report_is_current, verify_plan
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.recovery import solve_with_recovery


def _resize(plan: Plan, context: VerificationContext, **values: int) -> None:
    original = context.products["test_product"]
    replacement = ProductSnapshot.model_validate({**original.model_dump(), **values})
    context.products["test_product"] = replacement
    plan.items[0].snapshot = replacement.model_copy(deep=True)


def _codes(room: Room, plan: Plan, context: VerificationContext) -> set[str]:
    return {v.code for v in verify_plan(room, plan, context).violations}


def test_valid_plan_and_exact_budget(room: Room, plan: Plan, context: VerificationContext) -> None:
    report = verify_plan(room, plan, context)
    assert report.passed and report.complete
    assert report.total_cents == 11000
    assert report_is_current(report, room, plan, context)
    assert plan.verification is None  # A report is not silently attached or accepted by the UI.


@pytest.mark.parametrize(
    ("x", "swing", "blocked"),
    [(172, "inward", True), (180, "inward", False), (172, "outward", False)],
)
def test_fixed_pillar_in_entrance_door_swing(
    room: Room, plan: Plan, context: VerificationContext, x: int, swing: str, blocked: bool
) -> None:
    room.openings = [
        DoorOpening(
            id="entry", kind="door", wall=0, offset_cm=100, width_cm=80, hinge="end", swing=swing
        )
    ]
    room.obstacles = [
        Obstacle(id="pillar", kind="pillar", x_cm=x, y_cm=10, w_cm=5, d_cm=20, height_cm=150)
    ]
    report = verify_plan(room, plan, context)
    assert report.complete and report.passed is not blocked
    if not blocked:
        assert not report.violations
        return

    assert [(v.code, v.items, v.target) for v in report.violations] == [
        ("DOOR_SWING_BLOCKED", [], "entry")
    ]
    limits = SolveLimits(time_limit_s=2, max_candidates=5)
    result = solve_layout(room, plan, context, limits)
    assert result.status == "infeasible" and result.attempts == 0
    assert result.conflicts == report.violations

    def unexpected_substitution(*_args: object) -> None:
        pytest.fail("Changing the furniture selection cannot clear a fixed obstacle.")

    recovery = solve_with_recovery(room, plan, context, limits, substitute=unexpected_substitution)
    assert recovery.status == "stopped" and len(recovery.attempts) == 1


@pytest.mark.parametrize(
    ("depth", "notch_x", "diagonal", "swing", "blocked"),
    [
        (65, 180, False, "inward", True),
        (80, 180, False, "inward", False),
        (65, 180, True, "inward", True),
        (80, 180, True, "inward", False),
        (65, 180, False, "outward", False),
        (64, 132, False, "inward", False),  # A wall corner just touches the arc.
        (64, 133, False, "inward", True),
    ],
)
def test_inward_door_cannot_swing_through_room_wall(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    depth: int,
    notch_x: int,
    diagonal: bool,
    swing: str,
    blocked: bool,
) -> None:
    corners = [(0, 0), (300, 0), (300, 300), (notch_x, 300), (notch_x, depth), (0, depth)]
    if diagonal:
        # Exact rigid rotation by the 3-4-5 angle. Rebase to the room's origin.
        corners = [((3 * x - 4 * y) // 5, (4 * x + 3 * y) // 5) for x, y in corners]
    min_x = min(x for x, _ in corners)
    room.outline = [Point(x_cm=x - min_x, y_cm=y) for x, y in corners]
    room.openings = [
        DoorOpening(
            id="entry", kind="door", wall=0, offset_cm=100, width_cm=80, hinge="end", swing=swing
        )
    ]
    plan.items = []
    plan.placements = []
    context.required_item_ids = []
    report = verify_plan(room, plan, context)
    assert report.complete and report.passed is not blocked
    assert [(v.code, v.target) for v in report.violations] == (
        [("DOOR_SWING_BLOCKED", "entry")] if blocked else []
    )
    if blocked:
        result = solve_layout(room, plan, context, SolveLimits(time_limit_s=2, max_candidates=5))
        assert result.status == "infeasible" and result.attempts == 0
        assert result.conflicts == report.violations


@pytest.mark.parametrize(
    ("kind", "height", "x", "y", "w", "d", "blocked"),
    [
        ("inward", 150, 130, 0, 20, 20, True),
        ("outward", 150, 130, 0, 20, 20, False),
        ("sliding", 150, 130, 0, 20, 20, False),
        ("fixed", 150, 130, 0, 20, 20, False),
        (None, 150, 130, 0, 20, 20, False),
        ("inward", 75, 130, 0, 20, 20, False),
        ("inward", 150, 80, 70, 50, 20, False),
        ("inward", 150, 100, 0, 80, 80, True),
    ],
)
def test_fixed_obstacle_only_blocks_known_inward_window_swing(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    kind: str | None,
    height: int,
    x: int,
    y: int,
    w: int,
    d: int,
    blocked: bool,
) -> None:
    operation = {"kind": kind} if kind else None
    if kind in {"inward", "outward"}:
        operation["hinge"] = "end"
    window = WindowOpening.model_validate(
        {
            "id": "window",
            "kind": "window",
            "wall": 0,
            "offset_cm": 100,
            "width_cm": 80,
            "sill_height_cm": 75,
            "operation": operation,
        }
    )
    room.openings.append(window)
    room.obstacles = [
        Obstacle(id="pillar", kind="pillar", x_cm=x, y_cm=y, w_cm=w, d_cm=d, height_cm=height)
    ]
    report = verify_plan(room, plan, context)
    assert report.complete and report.passed is not blocked
    assert [(v.code, v.items, v.target) for v in report.violations] == (
        [("WINDOW_BLOCKED", [], "window")] if blocked else []
    )
    if blocked:
        result = solve_layout(room, plan, context, SolveLimits(time_limit_s=2, max_candidates=5))
        assert result.status == "infeasible" and result.attempts == 0
        assert result.conflicts == report.violations


@pytest.mark.parametrize(("x", "blocked"), [(80, False), (130, True)])
def test_checker_and_solver_agree_on_space_outside_door_arc(
    room: Room, plan: Plan, context: VerificationContext, x: int, blocked: bool
) -> None:
    room.openings.append(
        DoorOpening(
            id="second_door",
            kind="door",
            wall=0,
            offset_cm=100,
            width_cm=80,
            hinge="end",
            swing="inward",
        )
    )
    pose = plan.placements[0]
    pose.x_cm, pose.y_cm = x, 70
    plan.items[0].pinned = True
    context.pinned_placements = [pose]
    context.pinned_product_ids = {"cabinet": "test_product"}
    report = verify_plan(room, plan, context)
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=2, max_candidates=10))
    assert report.passed is not blocked
    assert (result.status == "verified") is not blocked
    if blocked:
        assert result.status == "infeasible"
        assert any(v.code == "DOOR_SWING_BLOCKED" for v in report.violations)
    else:
        assert result.plan.placements == [pose]


def test_doorless_checks_require_an_explicitly_disabled_route(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    room.openings = []
    context.entrance_id = None
    report = verify_plan(room, plan, context)
    assert not report.passed and not report.complete
    assert {issue.code for issue in report.input_issues} == {"INVALID_ENTRANCE"}
    limits = SolveLimits(time_limit_s=2, max_candidates=10)
    assert solve_layout(room, plan, context, limits).plan is None

    context.policy.require_walkway = False
    assert verify_plan(room, plan, context).passed
    assert solve_layout(room, plan, context, limits).status == "verified"
    plan.placements[0].x_cm = 260
    plan.budget_cents = context.budget_cents = 10999
    assert {"OUT_OF_ROOM", "OVER_BUDGET"} <= _codes(room, plan, context)


def test_disabled_route_does_not_allow_a_missing_or_invented_entrance(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    context.policy.require_walkway = False
    for opening_id in (None, "not_a_door"):
        context.entrance_id = opening_id
        report = verify_plan(room, plan, context)
        assert not report.passed and not report.complete
        assert {issue.code for issue in report.input_issues} == {"INVALID_ENTRANCE"}


def test_walkway_opt_out_skips_entrance_and_grid_but_keeps_budget_and_fit(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    room.openings[0].width_cm = 59
    assert "NO_WALKWAY" in _codes(room, plan, context)
    context.policy.require_walkway = False
    context.policy.max_grid_nodes = 1
    assert verify_plan(room, plan, context).passed
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=2, max_candidates=10))
    assert result.status == "verified", result.reason

    plan.budget_cents = context.budget_cents = 10999
    plan.placements[0].x_cm = 260
    assert _codes(room, plan, context) == {"OUT_OF_ROOM", "OVER_BUDGET", "CLEARANCE_BLOCKED"}


@pytest.mark.parametrize("overrun", [0, 1])
def test_budget_boundary(
    room: Room, plan: Plan, context: VerificationContext, overrun: int
) -> None:
    context.budget_cents -= overrun
    plan.budget_cents = context.budget_cents
    report = verify_plan(room, plan, context)
    assert report.passed == (overrun == 0)
    if overrun:
        assert report.violations[0].code == "OVER_BUDGET"
        assert report.violations[0].amount_cents == 1


@pytest.mark.parametrize("penetration", [0, 1])
@pytest.mark.parametrize(
    "kind",
    [
        "wall",
        "item",
        "obstacle",
        "radiator",
        "keep_free",
        "door",
        "window",
        "ceiling",
        "slope",
        "clearance",
    ],
)
def test_hard_constraint_boundary_and_violation(
    room: Room, plan: Plan, context: VerificationContext, kind: str, penetration: int
) -> None:
    p = plan.placements[0]
    if kind == "wall":
        p.x_cm = 250 + penetration
        code = "OUT_OF_ROOM"
    elif kind == "item":
        other = plan.items[0].model_copy(deep=True)
        other.id, other.priority = "other", 2
        plan.items.append(other)
        plan.placements.append(
            ItemPlacement(item="other", x_cm=150 - penetration, y_cm=100, rotation=0)
        )
        context.access_sides["other"] = ["front"]
        context.budget_cents = plan.budget_cents = 22000
        code = "ITEM_OVERLAP"
    elif kind in ("obstacle", "radiator", "clearance"):
        x, y = 150 - penetration, 100
        if kind == "radiator":
            x += 10
        if kind == "clearance":
            x, y = 100, 170 - penetration
        room.obstacles.append(
            Obstacle(
                id="block",
                kind="radiator" if kind == "radiator" else "pillar",
                x_cm=x,
                y_cm=y,
                w_cm=10,
                d_cm=10,
                height_cm=100,
            )
        )
        code = "CLEARANCE_BLOCKED" if kind == "clearance" else "OBSTACLE_OVERLAP"
    elif kind == "keep_free":
        room.keep_free_zones.append(
            KeepFreeZone(
                id="reserved",
                x_cm=150 - penetration,
                y_cm=100,
                w_cm=30,
                d_cm=30,
            )
        )
        code = "KEEP_FREE_BLOCKED"
    elif kind == "door":
        room.openings.append(
            DoorOpening(
                id="second_door",
                kind="door",
                wall=0,
                offset_cm=100,
                width_cm=80,
                hinge="end",
                swing="inward",
            )
        )
        p.x_cm, p.y_cm = 130, 80 - penetration
        code = "DOOR_SWING_BLOCKED"
    elif kind == "window":
        room.openings.append(
            WindowOpening(
                id="window",
                kind="window",
                wall=0,
                offset_cm=100,
                width_cm=100,
                sill_height_cm=70,
            )
        )
        p.y_cm = 60 - penetration
        code = "WINDOW_BLOCKED"
    elif kind == "ceiling":
        _resize(plan, context, height_cm=250 + penetration)
        code = "CEILING_TOO_LOW"
    else:
        room.sloped_zones.append(
            SlopedZone(
                id="slope",
                wall=0,
                low_height_cm=100,
                full_height_at_cm=200,
            )
        )
        _resize(plan, context, height_cm=175 + penetration)
        code = "CEILING_TOO_LOW"
    findings = _codes(room, plan, context)
    assert (code in findings) == bool(penetration)


@pytest.mark.parametrize(
    "rotation,x,y", [(0, 100, 179), (90, 69, 100), (180, 100, 69), (270, 179, 100)]
)
def test_directional_clearance_rotates(
    room: Room, plan: Plan, context: VerificationContext, rotation: int, x: int, y: int
) -> None:
    _resize(plan, context, w_cm=30, d_cm=50, front_clearance_cm=30)
    plan.placements[0].rotation = rotation
    room.obstacles.append(
        Obstacle(
            id="block",
            kind="pillar",
            x_cm=x,
            y_cm=y,
            w_cm=2,
            d_cm=2,
            height_cm=100,
        )
    )
    assert "CLEARANCE_BLOCKED" in _codes(room, plan, context)
    assert "OBSTACLE_OVERLAP" not in _codes(room, plan, context)


def test_window_sill_equality_is_allowed(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    room.openings.append(
        WindowOpening(
            id="window",
            kind="window",
            wall=0,
            offset_cm=100,
            width_cm=100,
            sill_height_cm=75,
        )
    )
    plan.placements[0].y_cm = 0
    assert verify_plan(room, plan, context).passed


def test_outward_door_has_no_inward_reservation(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    room.openings.append(
        DoorOpening(
            id="second_door",
            kind="door",
            wall=0,
            offset_cm=100,
            width_cm=80,
            hinge="start",
            swing="outward",
        )
    )
    plan.placements[0].y_cm = 0
    assert verify_plan(room, plan, context).passed


@pytest.mark.parametrize("x,invalid", [(50, False), (51, True)])
def test_concave_room_uses_outline_not_bounding_box(
    room: Room, plan: Plan, context: VerificationContext, x: int, invalid: bool
) -> None:
    room.outline = [
        Point(x_cm=x, y_cm=y)
        for x, y in [(0, 0), (300, 0), (300, 100), (100, 100), (100, 300), (0, 300)]
    ]
    plan.placements[0].x_cm, plan.placements[0].y_cm = x, 120
    assert ("OUT_OF_ROOM" in _codes(room, plan, context)) == invalid


@pytest.mark.parametrize("gap,passes", [(60, True), (59, False)])
def test_exact_walkway_width_and_one_cm_too_narrow(
    room: Room, plan: Plan, context: VerificationContext, gap: int, passes: bool
) -> None:
    room.openings[0].offset_cm = 110
    room.obstacles = [
        Obstacle(id="top", kind="pillar", x_cm=100, y_cm=0, w_cm=20, d_cm=180 - gap, height_cm=100),
        Obstacle(id="bottom", kind="pillar", x_cm=100, y_cm=180, w_cm=20, d_cm=120, height_cm=100),
    ]
    _resize(plan, context, w_cm=30, d_cm=30, front_clearance_cm=0)
    plan.placements[0].x_cm, plan.placements[0].y_cm = 220, 135
    report = verify_plan(room, plan, context)
    assert report.passed == passes
    assert ("NO_WALKWAY" in {v.code for v in report.violations}) != passes


@pytest.mark.parametrize("door_width,passes", [(60, True), (59, False)])
def test_entrance_width_boundary(
    room: Room, plan: Plan, context: VerificationContext, door_width: int, passes: bool
) -> None:
    room.openings[0].width_cm = door_width
    assert verify_plan(room, plan, context).passed == passes


def test_access_side_rotates_and_every_required_side_is_checked(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _resize(plan, context, front_clearance_cm=0)
    plan.placements[0].x_cm = 0
    context.access_sides["cabinet"] = ["front", "left"]
    assert "NO_WALKWAY" in _codes(room, plan, context)
    context.access_sides["cabinet"] = ["front"]
    assert verify_plan(room, plan, context).passed
    plan.placements[0].rotation = 90
    assert "NO_WALKWAY" in _codes(room, plan, context)


@pytest.mark.parametrize(
    "change,code",
    [
        ("price", "PRODUCT_CHANGED"),
        ("product", "UNKNOWN_PRODUCT"),
        ("budget", "BUDGET_CHANGED"),
        ("catalogue", "CATALOGUE_MISMATCH"),
        ("revision", "ROOM_MISMATCH"),
        ("required", "MISSING_REQUIRED_ITEM"),
        ("pin", "PIN_CHANGED"),
        ("access", "MISSING_ACCESS_SIDE"),
        ("entrance", "INVALID_ENTRANCE"),
        ("grid", "GRID_LIMIT"),
        ("rotation", "ROTATION_NOT_ALLOWED"),
    ],
)
def test_candidate_cannot_rewrite_trusted_constraints(
    room: Room, plan: Plan, context: VerificationContext, change: str, code: str
) -> None:
    if change == "price":
        plan.items[0].snapshot.price_cents = 1
    elif change == "product":
        plan.items[0].product_id = "invented"
    elif change == "budget":
        plan.budget_cents = 999999
    elif change == "catalogue":
        plan.catalogue_snapshot = "different"
    elif change == "revision":
        plan.room_revision = 2
    elif change == "required":
        context.required_item_ids.append("missing")
    elif change == "pin":
        plan.items[0].pinned = True
    elif change == "access":
        context.access_sides = {}
    elif change == "entrance":
        context.entrance_id = "missing"
    elif change == "grid":
        context.policy.max_grid_nodes = 10
    else:
        context.policy.allowed_rotations = [0]
        plan.placements[0].rotation = 90
    report = verify_plan(room, plan, context)
    assert not report.passed and not report.complete
    assert code in {i.code for i in report.input_issues}


def test_pin_preservation(room: Room, plan: Plan, context: VerificationContext) -> None:
    plan.items[0].pinned = True
    context.pinned_placements = [plan.placements[0].model_copy(deep=True)]
    context.pinned_product_ids = {"cabinet": "test_product"}
    assert verify_plan(room, plan, context).passed
    plan.placements[0].x_cm += 1
    assert not verify_plan(room, plan, context).passed


def test_owned_item_preservation(room: Room, plan: Plan, context: VerificationContext) -> None:
    room.owned_items.append(
        OwnedItem(
            id="owned",
            label="Synthetic owned item",
            w_cm=30,
            d_cm=30,
            height_cm=50,
            mode="fixed",
            placement=Placement(x_cm=200, y_cm=30, rotation=0),
        )
    )
    assert not verify_plan(room, plan, context).passed
    plan.items.append(OwnedRef(id="kept", source="owned", owned_item_id="owned"))
    plan.placements.append(ItemPlacement(item="kept", x_cm=200, y_cm=30, rotation=0))
    context.access_sides["kept"] = ["front"]
    assert verify_plan(room, plan, context).passed
    plan.placements[1].y_cm = 31
    assert not verify_plan(room, plan, context).passed


def test_current_report_includes_policy_and_original_pins(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    report = verify_plan(room, plan, context)
    context.policy.walkway_width_cm += 1
    assert not report_is_current(report, room, plan, context)
    context.policy.walkway_width_cm -= 1
    context.pinned_placements = [plan.placements[0].model_copy(deep=True)]
    context.pinned_product_ids = {"cabinet": "test_product"}
    assert not report_is_current(report, room, plan, context)
    context.pinned_placements = []
    context.pinned_product_ids = {}
    plan.placements[0].x_cm += 1
    assert not report_is_current(report, room, plan, context)


def test_mutated_malformed_structure_is_revalidated(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    plan.placements[0].x_cm = -1
    with pytest.raises(ValidationError):
        verify_plan(room, plan, context)


def test_report_cannot_pass_incomplete_checks(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    report = verify_plan(room, plan, context)
    with pytest.raises(ValidationError):
        CheckReport.model_validate({**report.model_dump(), "complete": False})


def test_checker_does_not_rely_on_schema_geometry_helpers(
    room: Room, plan: Plan, context: VerificationContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Schema validation may call these. Sabotage their answers and ensure the
    # independent checker still rejects an invalid placement from raw coordinates.
    monkeypatch.setattr(Room, "contains_rect", lambda *args: True)
    monkeypatch.setattr(Room, "bounding_box", lambda *args: (10000, 10000))
    monkeypatch.setattr(Room, "wall_length_cm", lambda *args: 10000)
    plan.placements[0].x_cm = 301
    report = verify_plan(room, plan, context)
    assert not report.passed
    assert "OUT_OF_ROOM" in {v.code for v in report.violations}


def test_pinned_product_cannot_be_substituted(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    plan.items[0].pinned = True
    context.pinned_placements = [plan.placements[0].model_copy(deep=True)]
    context.pinned_product_ids = {"cabinet": "test_product"}
    context.products["another_product"] = context.products["test_product"].model_copy(deep=True)
    plan.items[0].product_id = "another_product"
    report = verify_plan(room, plan, context)
    assert not report.passed
    assert "PIN_CHANGED" in {i.code for i in report.input_issues}


@pytest.mark.parametrize("wall", [0, 1, 2, 3])
@pytest.mark.parametrize("height,valid", [(175, True), (176, False)])
def test_slope_from_every_wall_checks_nearest_footprint_edge(
    room: Room, plan: Plan, context: VerificationContext, wall: int, height: int, valid: bool
) -> None:
    room.sloped_zones = [
        SlopedZone(
            id="roof",
            wall=wall,
            low_height_cm=100,
            full_height_at_cm=200,
        )
    ]
    _resize(plan, context, height_cm=height, front_clearance_cm=0)
    # Each footprint starts exactly 100 cm inward from the selected wall.
    plan.placements[0].x_cm, plan.placements[0].y_cm = {
        0: (100, 100),
        1: (150, 100),
        2: (100, 150),
        3: (100, 100),
    }[wall]
    roof_findings = [v for v in verify_plan(room, plan, context).violations if v.target == "roof"]
    assert not roof_findings if valid else roof_findings[0].amount_cm == 1


def test_two_slopes_use_the_lower_ceiling_over_the_whole_item(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    room.sloped_zones = [
        SlopedZone(id="left_roof", wall=3, low_height_cm=100, full_height_at_cm=150),
        SlopedZone(id="right_roof", wall=1, low_height_cm=100, full_height_at_cm=150),
    ]
    _resize(plan, context, w_cm=100, height_cm=201, front_clearance_cm=0)
    # Centre is at ridge height 250; both outside edges only have 200 cm.
    report = verify_plan(room, plan, context)
    assert {v.target for v in report.violations if v.code == "CEILING_TOO_LOW"} == {
        "left_roof",
        "right_roof",
    }
    _resize(plan, context, height_cm=200)
    assert verify_plan(room, plan, context).passed


@pytest.mark.parametrize(
    "rotation,wall,x,y,dx,dy",
    [
        (0, 2, 100, 80, 0, 1),
        (90, 3, 170, 100, -1, 0),
        (180, 0, 100, 170, 0, -1),
        (270, 1, 80, 100, 1, 0),
    ],
)
@pytest.mark.parametrize("overrun", [0, 1])
def test_full_operating_rectangle_needs_roof_headroom_in_each_direction(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    rotation: int,
    wall: int,
    x: int,
    y: int,
    dx: int,
    dy: int,
    overrun: int,
) -> None:
    # The closed 200 cm cabinet fits in both cases. Its full-height door reaches
    # exactly 120 cm from the knee wall, or one cm into insufficient roof height.
    _resize(plan, context, height_cm=200, front_clearance_cm=50)
    room.sloped_zones = [SlopedZone(id="roof", wall=wall, low_height_cm=100, full_height_at_cm=180)]
    plan.placements = [
        ItemPlacement(
            item="cabinet", x_cm=x + overrun * dx, y_cm=y + overrun * dy, rotation=rotation
        )
    ]
    report = verify_plan(room, plan, context)
    assert report.complete and not report.input_issues
    assert report.passed == (overrun == 0), report
    assert not any(v.code == "CEILING_TOO_LOW" for v in report.violations)
    if overrun:
        assert [(v.code, v.target, v.amount_cm) for v in report.violations] == [
            ("CLEARANCE_BLOCKED", "roof", 1)
        ]


def test_drag_cannot_open_a_tall_door_into_the_roof(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _resize(plan, context, height_cm=200, front_clearance_cm=50)
    room.sloped_zones = [SlopedZone(id="roof", wall=0, low_height_cm=100, full_height_at_cm=180)]
    plan.placements = [ItemPlacement(item="cabinet", x_cm=100, y_cm=170, rotation=180)]
    accepted = verify_plan(room, plan, context)
    assert accepted.passed
    plan.verification = Verification(
        passed=True,
        checker_version=accepted.checker_version,
        checked_at=accepted.checked_at,
        input_hash=accepted.input_hash,
        total_cents=accepted.total_cents,
        violations=[],
    )
    before = plan.model_dump_json()
    candidate, report = preview_placement(
        room, plan, context, ItemPlacement(item="cabinet", x_cm=100, y_cm=169, rotation=180)
    )
    assert report.complete and not report.passed
    assert {v.code for v in report.violations} == {"CLEARANCE_BLOCKED"}
    assert candidate.verification is None
    assert plan.model_dump_json() == before
    assert report_is_current(report, room, candidate, context)
    assert not report_is_current(accepted, room, candidate, context)


def test_reports_predating_operational_roof_checks_are_not_current(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    report = verify_plan(room, plan, context)
    assert report.passed and report_is_current(report, room, plan, context)
    previous = report.model_copy(update={"checker_version": "independent-0.5.0"})
    assert not report_is_current(previous, room, plan, context)


@pytest.mark.parametrize("x,passes", [(120, True), (251, False)])
def test_drag_preview_does_not_mutate_the_original_plan(
    room: Room, plan: Plan, context: VerificationContext, x: int, passes: bool
) -> None:
    before = plan.model_dump_json()
    candidate, report = preview_placement(
        room, plan, context, ItemPlacement(item="cabinet", x_cm=x, y_cm=100, rotation=0)
    )
    assert report.passed == passes
    assert plan.model_dump_json() == before
    assert candidate.verification is None
    assert report_is_current(report, room, candidate, context)
    assert not report_is_current(report, room, plan, context)


def test_drag_cannot_move_a_pin(room: Room, plan: Plan, context: VerificationContext) -> None:
    plan.items[0].pinned = True
    context.pinned_placements = [plan.placements[0].model_copy(deep=True)]
    context.pinned_product_ids = {"cabinet": "test_product"}
    _, report = preview_placement(
        room, plan, context, ItemPlacement(item="cabinet", x_cm=120, y_cm=100, rotation=0)
    )
    assert not report.passed
    assert "PIN_CHANGED" in {i.code for i in report.input_issues}


def test_candidate_verification_is_never_evidence(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    plan.placements[0].x_cm = 251
    plan.verification = Verification(
        passed=True,
        checker_version="invented",
        checked_at=datetime.now(UTC),
        input_hash=compute_input_hash(plan, room),
        total_cents=11000,
        violations=[],
    )
    report = verify_plan(room, plan, context)
    assert not report.passed
    assert "OUT_OF_ROOM" in {v.code for v in report.violations}


def test_unplaced_selection_is_incomplete(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    plan.placements = []
    report = verify_plan(room, plan, context)
    assert not report.complete and not report.passed
    assert [v.code for v in report.violations] == ["UNPLACED_ITEM"]


def test_grid_edges_cannot_jump_a_thin_barrier(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    context.policy.walkway_width_cm = 2
    room.obstacles = [
        Obstacle(
            id="thin_wall",
            kind="pillar",
            x_cm=102,
            y_cm=0,
            w_cm=1,
            d_cm=300,
            height_cm=200,
        )
    ]
    plan.placements[0].x_cm = 200
    # Nodes at x=100 and x=105 are individually free; their connecting edge is not.
    assert "NO_WALKWAY" in _codes(room, plan, context)


def test_clearance_must_remain_inside_the_room(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    plan.placements[0].x_cm = 0
    plan.placements[0].rotation = 90
    assert "CLEARANCE_BLOCKED" in _codes(room, plan, context)


def test_zero_operational_clearance_does_not_remove_access_requirement(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _resize(plan, context, front_clearance_cm=0)
    plan.placements[0].y_cm = 250
    report = verify_plan(room, plan, context)
    assert "NO_WALKWAY" in {v.code for v in report.violations}
    assert "CLEARANCE_BLOCKED" not in {v.code for v in report.violations}


def test_narrow_entrance_keeps_fit_and_budget_checks(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    context.policy.require_walkway = False
    room.openings[0].width_cm = 59
    assert verify_plan(room, plan, context).passed
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=2, max_candidates=10))
    assert result.status == "verified", result.reason

    plan.budget_cents = context.budget_cents = 10999
    plan.placements[0].x_cm = 260
    assert _codes(room, plan, context) == {"OUT_OF_ROOM", "OVER_BUDGET", "CLEARANCE_BLOCKED"}


def test_explicit_access_policy_fields_are_preserved(
    context: VerificationContext,
) -> None:
    legacy = context.model_dump()
    legacy["policy"].update(walkway_width_cm=60, require_walkway=True, max_grid_nodes=1)
    restored = VerificationContext.model_validate(legacy)
    assert restored.policy.require_walkway
    assert restored.policy.walkway_width_cm == 60
    assert restored.policy.max_grid_nodes == 1


def test_item_at_wall_without_operating_clearance_passes(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    context.policy.require_walkway = False
    _resize(plan, context, front_clearance_cm=0)
    plan.placements[0].y_cm = 250
    report = verify_plan(room, plan, context)
    assert report.passed
