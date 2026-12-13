"""Proven selection facts and conservative entrance diagnostics, using authored rooms."""

import pytest
from pydantic import ValidationError

from roomcraft_schema import (
    ItemPlacement,
    Plan,
    Room,
    SolveLimits,
    SolveResult,
    VerificationContext,
    Violation,
)
from roomcraft_solver.explanations import render_solve_explanation
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.recovery import solve_with_recovery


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
