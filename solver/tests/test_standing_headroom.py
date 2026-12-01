"""Authored roof/access boundaries, not physical usability or measured-room evidence."""

import pytest
from ortools.sat.python import cp_model
from pydantic import ValidationError

from roomcraft_schema import (
    Obstacle,
    Plan,
    Point,
    Room,
    SlopedZone,
    SolveLimits,
    VerificationContext,
)
from roomcraft_solver.checker import (
    _headroom_deficits,
    context_hash,
    report_is_current,
    verify_plan,
)
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.placement_model import PlacementModel


def configure(
    plan: Plan,
    context: VerificationContext,
    *,
    x: int,
    y: int,
    width: int = 50,
    depth: int = 50,
    clearance: int = 0,
    rotation: int = 0,
) -> None:
    context.policy.standing_headroom_cm = 200
    product = context.products["test_product"]
    product.w_cm, product.d_cm, product.height_cm = width, depth, 75
    product.front_clearance_cm = clearance
    plan.items[0].snapshot = product.model_copy(deep=True)
    pose = plan.placements[0]
    pose.x_cm, pose.y_cm, pose.rotation = x, y, rotation
    plan.items[0].pinned = True
    context.pinned_placements = [pose.model_copy()]
    context.pinned_product_ids = {"cabinet": "test_product"}


def solve_expected(room: Room, plan: Plan, context: VerificationContext, *, passes: bool) -> None:
    before = [v.model_dump() for v in (room, plan, context)]
    report = verify_plan(room, plan, context)
    assert report.passed is passes, report
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=3, max_candidates=4))
    assert result.status == ("verified" if passes else "infeasible"), result
    assert [v.model_dump() for v in (room, plan, context)] == before


@pytest.mark.parametrize("height,passes", [(200, True), (199, False)])
@pytest.mark.parametrize("clearance", [0, 60])
def test_flat_standing_height_boundary(
    room: Room, plan: Plan, context: VerificationContext, height: int, passes: bool, clearance: int
) -> None:
    configure(plan, context, x=100, y=100, clearance=clearance)
    room.ceiling_height_cm = height
    solve_expected(room, plan, context, passes=passes)
    if not passes:
        assert "NO_WALKWAY" in {v.code for v in verify_plan(room, plan, context).violations}


@pytest.mark.parametrize("angle", [0, 90, 180, 270])
@pytest.mark.parametrize("near_y,passes", [(50, True), (49, False)])
@pytest.mark.parametrize("clearance", [0, 60])
def test_low_furniture_and_rotated_standing_access_are_distinct(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    angle: int,
    near_y: int,
    passes: bool,
    clearance: int,
) -> None:
    x, y = 100, near_y
    for _ in range(angle // 90):
        x, y = 300 - y - 50, x
    configure(plan, context, x=x, y=y, rotation=angle, clearance=clearance)
    room.openings[0].wall = (3 + angle // 90) % 4
    room.sloped_zones = [
        SlopedZone(id="roof", wall=angle // 90, low_height_cm=100, full_height_at_cm=150)
    ]
    report = verify_plan(room, plan, context)
    assert "CEILING_TOO_LOW" not in {v.code for v in report.violations}
    assert ("CLEARANCE_BLOCKED" in {v.code for v in report.violations}) == (
        not passes and clearance > 0
    )
    solve_expected(room, plan, context, passes=passes)


@pytest.mark.parametrize("open_high_route", [False, True])
def test_route_must_go_through_a_continuously_high_passage(
    room: Room, plan: Plan, context: VerificationContext, open_high_route: bool
) -> None:
    configure(plan, context, x=220, y=180, width=30, depth=30)
    room.ceiling_height_cm = 350
    room.sloped_zones = [SlopedZone(id="roof", wall=0, low_height_cm=50, full_height_at_cm=300)]
    bottom_start = 210 if open_high_route else 180
    room.obstacles = [
        Obstacle(id="top", kind="pillar", x_cm=100, y_cm=0, w_cm=20, d_cm=120, height_cm=100),
        Obstacle(
            id="bottom",
            kind="pillar",
            x_cm=100,
            y_cm=bottom_start,
            w_cm=20,
            d_cm=300 - bottom_start,
            height_cm=100,
        ),
    ]
    # Local standing access is clear on the far side. Only the connecting passage fails.
    model = PlacementModel(room, plan, context)
    assert cp_model.CpSolver().solve(model.model) in (cp_model.OPTIMAL, cp_model.FEASIBLE)
    solve_expected(room, plan, context, passes=open_high_route)
    if not open_high_route:
        assert [v.code for v in verify_plan(room, plan, context).violations] == ["NO_WALKWAY"]
        result = solve_layout(room, plan, context, SolveLimits(time_limit_s=3, max_candidates=1))
        assert result.status == "search_limit"
        assert result.rejected_candidates == 1
        assert result.candidate_rejection_codes == {"NO_WALKWAY": 1}
        assert result.plan is None


@pytest.mark.parametrize("low,passes", [(200, True), (199, False)])
def test_entrance_threshold_has_standing_headroom(
    room: Room, plan: Plan, context: VerificationContext, low: int, passes: bool
) -> None:
    configure(plan, context, x=100, y=100)
    room.sloped_zones = [
        SlopedZone(id="entrance_roof", wall=3, low_height_cm=low, full_height_at_cm=1)
    ]
    # Every interior grid centre is high enough; the threshold sweep reaches the wall.
    solve_expected(room, plan, context, passes=passes)


@pytest.mark.parametrize("depth,passes", [(40, True), (41, False)])
def test_opposed_slopes_both_constrain_the_whole_approach(
    room: Room, plan: Plan, context: VerificationContext, depth: int, passes: bool
) -> None:
    configure(plan, context, x=200, y=100, width=30, depth=depth)
    room.openings[0].offset_cm = 110
    room.sloped_zones = [
        SlopedZone(id="north", wall=0, low_height_cm=100, full_height_at_cm=150),
        SlopedZone(id="south", wall=2, low_height_cm=100, full_height_at_cm=150),
    ]
    solve_expected(room, plan, context, passes=passes)


def test_internal_slope_band_between_rectangle_corners_is_not_missed(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    room.outline = [
        Point(x_cm=x, y_cm=y)
        for x, y in [
            (0, 0),
            (400, 0),
            (400, 300),
            (250, 300),
            (250, 100),
            (200, 100),
            (200, 300),
            (0, 300),
        ]
    ]
    room.openings[0].wall = 7
    room.sloped_zones = [
        SlopedZone(id="internal_roof", wall=4, low_height_cm=100, full_height_at_cm=100)
    ]
    configure(plan, context, x=180, y=0, width=90, depth=20, clearance=60)
    # The standing rectangle spans x=180..270. The roof band is only x=200..250,
    # so none of its corners belongs to the slope, but its interior is too low.
    report = verify_plan(room, plan, context)
    assert any(
        v.code == "CLEARANCE_BLOCKED" and v.target == "internal_roof" for v in report.violations
    )
    assert not any(v.code == "CEILING_TOO_LOW" for v in report.violations)
    solve_expected(room, plan, context, passes=False)


def test_non_access_motion_strip_does_not_become_a_standing_zone(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    configure(plan, context, x=100, y=50, clearance=60)
    context.products["test_product"].back_clearance_cm = 20
    plan.items[0].snapshot.back_clearance_cm = 20
    room.sloped_zones = [SlopedZone(id="roof", wall=0, low_height_cm=100, full_height_at_cm=150)]
    # Back motion needs the existing assembled height, not standing height.
    solve_expected(room, plan, context, passes=True)


def test_every_required_access_side_needs_standing_headroom(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    configure(plan, context, x=100, y=90, clearance=60)
    context.products["test_product"].back_clearance_cm = 20
    plan.items[0].snapshot.back_clearance_cm = 20
    context.access_sides["cabinet"] = ["front", "back"]
    room.sloped_zones = [SlopedZone(id="roof", wall=0, low_height_cm=100, full_height_at_cm=150)]
    solve_expected(room, plan, context, passes=False)
    context.policy.standing_headroom_cm = None
    assert verify_plan(room, plan, context).passed


def test_movable_solver_selects_a_high_enough_access_area(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    configure(plan, context, x=100, y=49, clearance=60)
    room.sloped_zones = [SlopedZone(id="roof", wall=0, low_height_cm=100, full_height_at_cm=150)]
    assert not verify_plan(room, plan, context).passed
    plan.items[0].pinned = False
    context.pinned_placements, context.pinned_product_ids = [], {}
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=3, max_candidates=20))
    assert result.status == "verified", result
    assert verify_plan(room, result.plan, context).passed
    assert result.plan.placements != plan.placements


def test_missing_access_metadata_is_still_invalid_input(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    configure(plan, context, x=100, y=100, clearance=60)
    context.access_sides = {}
    report = verify_plan(room, plan, context)
    assert [issue.code for issue in report.input_issues] == ["MISSING_ACCESS_SIDE"]
    assert not report.passed


@pytest.mark.parametrize("edge,deficits", [(50.5, []), (50, [("roof", 1)])])
def test_half_centimetre_sweep_height_uses_exact_rise_run(
    room: Room, edge: float, deficits: list[tuple[str, int]]
) -> None:
    room.ceiling_height_cm = 301
    room.sloped_zones = [SlopedZone(id="roof", wall=3, low_height_cm=99, full_height_at_cm=101)]
    assert _headroom_deficits(room, (edge, 100, 150, 200), 200) == deficits


def test_policy_change_invalidates_previous_success(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    room.ceiling_height_cm = 199
    legacy = verify_plan(room, plan, context)
    assert legacy.passed and context.policy.standing_headroom_cm is None
    legacy_hash = context_hash(context)
    context.policy.standing_headroom_cm = 200
    assert not report_is_current(legacy, room, plan, context)
    assert context_hash(context) != legacy_hash
    assert not verify_plan(room, plan, context).passed
    context.policy.standing_headroom_cm = None
    assert context_hash(context) == legacy_hash
    assert report_is_current(legacy, room, plan, context)


@pytest.mark.parametrize("invalid", [0, -1, 199.5, True, "200"])
def test_standing_policy_is_strict_positive_integer(
    context: VerificationContext, invalid: object
) -> None:
    raw = context.model_dump()
    raw["policy"]["standing_headroom_cm"] = invalid
    with pytest.raises(ValidationError):
        VerificationContext.model_validate(raw)
