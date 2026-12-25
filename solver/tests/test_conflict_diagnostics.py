"""Proven selection facts and conservative entrance diagnostics, using authored rooms."""

import pytest
from pydantic import ValidationError

from roomcraft_schema import (
    ItemPlacement,
    Plan,
    Point,
    Room,
    SlopedZone,
    SolveLimits,
    SolveResult,
    VerificationContext,
    Violation,
)
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.explanations import render_solve_explanation
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.placement_precheck import entrance_conflict
from roomcraft_solver.recovery import solve_with_recovery


@pytest.mark.parametrize("wall", [0, 1, 2, 3])
@pytest.mark.parametrize("low,expected", [(200, None), (199, 1)])
def test_threshold_height_boundary_at_every_wall(
    room: Room, plan: Plan, context: VerificationContext, wall: int, low: int, expected: int | None
) -> None:
    room.openings[0].wall = wall
    room.sloped_zones = [SlopedZone(id="roof", wall=wall, low_height_cm=low, full_height_at_cm=1)]
    context.policy.standing_headroom_cm = 200
    conflict = entrance_conflict(room, context)
    assert (conflict.amount_cm if conflict else None) == expected
    if conflict:
        result = solve_layout(room, plan, context, SolveLimits(time_limit_s=1, max_candidates=1))
        assert result.status == "infeasible"
        assert result.attempts == 0
        assert result.conflicts == [conflict]
        assert result.plan is None


@pytest.mark.parametrize("door_width,expected", [(60, None), (59, 1)])
def test_entrance_width_boundary(
    room: Room, context: VerificationContext, door_width: int, expected: int | None
) -> None:
    room.openings[0].width_cm = door_width
    conflict = entrance_conflict(room, context)
    assert (conflict.amount_cm if conflict else None) == expected


def test_wide_door_can_use_high_end(room: Room, plan: Plan, context: VerificationContext) -> None:
    room.openings[0].offset_cm = 0
    room.openings[0].width_cm = 200
    context.policy.standing_headroom_cm = 200
    room.sloped_zones = [SlopedZone(id="roof", wall=2, low_height_cm=100, full_height_at_cm=100)]
    # The opening starts under a low adjacent roof but has room for a 60 cm high approach.
    assert entrance_conflict(room, context) is None
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=3, max_candidates=10))
    assert result.status == "verified"
    assert verify_plan(room, result.plan, context).passed


def test_opposed_roofs_must_share_one_threshold_position(
    room: Room, context: VerificationContext
) -> None:
    room.openings[0].offset_cm = 0
    room.openings[0].width_cm = 300
    room.sloped_zones = [
        SlopedZone(id="top", wall=0, low_height_cm=100, full_height_at_cm=200),
        SlopedZone(id="bottom", wall=2, low_height_cm=100, full_height_at_cm=200),
    ]
    context.policy.standing_headroom_cm = 200
    # At the best centre y=150 the 60 cm square reaches y=120 and y=180.
    # Both roofs then give 190 cm: checking each roof's best end independently is unsound.
    conflict = entrance_conflict(room, context)
    assert conflict is not None
    assert conflict.amount_cm == 10


def test_diagonal_entrance_keeps_checker_path(room: Room, context: VerificationContext) -> None:
    room.outline = [Point(x_cm=0, y_cm=0), Point(x_cm=300, y_cm=0), Point(x_cm=0, y_cm=300)]
    room.openings[0].wall = 1
    room.sloped_zones = [SlopedZone(id="roof", wall=0, low_height_cm=100, full_height_at_cm=200)]
    context.policy.standing_headroom_cm = 200
    room = Room.model_validate(room.model_dump())
    assert entrance_conflict(room, context) is None


def test_concave_roof_does_not_extend_behind_its_wall(
    room: Room, context: VerificationContext
) -> None:
    room.outline = [
        Point(x_cm=x, y_cm=y)
        for x, y in [
            (0, 0),
            (300, 0),
            (300, 100),
            (100, 100),
            (100, 200),
            (300, 200),
            (300, 300),
            (0, 300),
        ]
    ]
    room.openings[0].wall = 6
    room.openings[0].offset_cm = 100
    room.sloped_zones = [SlopedZone(id="roof", wall=2, low_height_cm=100, full_height_at_cm=100)]
    context.policy.standing_headroom_cm = 200
    room = Room.model_validate(room.model_dump())
    # The upper wing's roof band is behind this entrance in the lower wing.
    assert entrance_conflict(room, context) is None


def test_budget_conflict_reaches_recovery(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    plan.budget_cents = context.budget_cents = 10999
    result = solve_with_recovery(room, plan, context, SolveLimits(time_limit_s=1, max_candidates=1))
    assert result.attempts[0].result.conflicts == [Violation(code="OVER_BUDGET", amount_cents=1)]
    assert result.feedback.violations == result.attempts[0].result.conflicts


@pytest.mark.parametrize("size,expected", [(300, None), (301, 1)])
def test_item_bounding_dimension_boundary(
    room: Room, plan: Plan, context: VerificationContext, size: int, expected: int | None
) -> None:
    snapshot = context.products["test_product"]
    snapshot.w_cm = snapshot.d_cm = size
    snapshot.front_clearance_cm = 0
    plan.items[0].snapshot = snapshot.model_copy(deep=True)
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=1, max_candidates=1))
    facts = [v for v in result.conflicts if v.code == "OUT_OF_ROOM"]
    assert (facts[0].amount_cm if facts else None) == expected


@pytest.mark.parametrize("height,expected", [(250, None), (251, 1)])
def test_unpinned_item_ceiling_boundary(
    room: Room, plan: Plan, context: VerificationContext, height: int, expected: int | None
) -> None:
    snapshot = context.products["test_product"]
    snapshot.height_cm = height
    plan.items[0].snapshot = snapshot.model_copy(deep=True)
    assert not plan.items[0].pinned and context.pinned_placements == []
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=3, max_candidates=10))
    if expected is None:
        assert result.status == "verified"
        assert result.conflicts == []
    else:
        assert result.status == "infeasible" and result.attempts == 0
        assert result.conflicts == [
            Violation(code="CEILING_TOO_LOW", items=["cabinet"], amount_cm=expected)
        ]
        assert render_solve_explanation(room, context, result).facts[0].value == expected


def test_unpinned_packing_failure_has_no_invented_measured_cause(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    snapshot = context.products["test_product"]
    snapshot.w_cm, snapshot.d_cm = 300, 250
    plan.items[0].snapshot = snapshot.model_copy(deep=True)
    assert not plan.items[0].pinned and context.pinned_placements == []
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=3, max_candidates=20))
    assert result.status == "infeasible"
    assert result.plan is None and result.conflicts == []
    explanation = render_solve_explanation(room, context, result)
    assert explanation.state == "infeasible" and explanation.facts == ()


def test_fixed_door_overlap_reports_measured_amount(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    pose = ItemPlacement(item="cabinet", x_cm=68, y_cm=220, rotation=0)
    plan.items[0].pinned = True
    context.pinned_placements = [pose]
    context.pinned_product_ids = {"cabinet": "test_product"}
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=1, max_candidates=1))
    assert result.status == "infeasible"
    assert result.attempts == 0
    assert [v for v in result.conflicts if v.code == "DOOR_SWING_BLOCKED"] == [
        Violation(code="DOOR_SWING_BLOCKED", items=["cabinet"], target="entry", amount_cm=12)
    ]


def test_unknown_solve_cannot_claim_proven_conflict() -> None:
    with pytest.raises(ValidationError, match="proven conflicts"):
        SolveResult(
            status="timeout",
            attempts=0,
            elapsed_s=1,
            reason="Unresolved",
            conflicts=[Violation(code="DOOR_SWING_BLOCKED", amount_cm=12)],
        )
