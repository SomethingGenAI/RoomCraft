"""Authored recovery regressions; scripted failures are not live model/KPI evidence."""

from __future__ import annotations

import pytest
from test_recovery import _add_optional, _oversize

from roomcraft_schema import (
    Plan,
    RecoveryFeedback,
    Room,
    SolveLimits,
    SolveResult,
    VerificationContext,
)
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.recovery import solve_with_recovery


def _scheduled() -> SolveLimits:
    return SolveLimits(
        time_limit_s=110,
        max_candidates=200,
        max_recovery_candidates=800,
        recovery_round_candidates=[200, 300, 300],
    )


@pytest.mark.parametrize("status", ["search_limit", "timeout"])
def test_unresolved_optional_removal_reaches_verified_substitution(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    monkeypatch: pytest.MonkeyPatch,
    status: str,
) -> None:
    _oversize(plan, context)
    _add_optional(plan, context, "first", 2, 0)
    _add_optional(plan, context, "last", 3, 0)
    original = plan.model_dump_json()
    clock, calls, substitutions = [0.0], [], []
    monkeypatch.setattr("roomcraft_solver.recovery.monotonic", lambda: clock[0])

    def solve(
        room: Room, selection: Plan, trusted: VerificationContext, limits: SolveLimits
    ) -> SolveResult:
        calls.append(limits)
        if len(calls) <= 2:
            clock[0] += limits.time_limit_s
            return SolveResult(
                status=status,
                reason="Authored unresolved search.",
                attempts=limits.max_candidates,
                elapsed_s=limits.time_limit_s,
            )
        return solve_layout(room, selection, trusted, limits)

    def substitute(proposal: Plan, feedback: RecoveryFeedback) -> Plan:
        substitutions.append(feedback)
        assert {item.id for item in proposal.items} == {"cabinet", "first"}
        assert feedback.reason.startswith(f"Feasibility is unknown ({status}):")
        assert feedback.violations == []
        assert feedback.remaining_candidates == 300
        assert feedback.remaining_time_s == pytest.approx(27.5)
        proposal.items[0].product_id = "small"
        proposal.items[0].snapshot = context.products["small"].model_copy(deep=True)
        return proposal

    monkeypatch.setattr("roomcraft_solver.placement.solve_layout", solve)
    result = solve_with_recovery(room, plan, context, _scheduled(), substitute=substitute)
    assert result.status == "verified", result
    assert [attempt.resolved_by for attempt in result.attempts] == ["initial", "rule", "agent"]
    assert [limits.max_candidates for limits in calls] == [200, 200, 300]
    assert [limits.time_limit_s for limits in calls] == pytest.approx([27.5, 27.5, 27.5])
    assert len(substitutions) == 1
    final = result.attempts[-1].result.plan
    assert {item.id for item in final.items} == {"cabinet", "first"}
    assert verify_plan(room, final, context).passed
    assert plan.model_dump_json() == original


def test_all_rounds_share_one_thousand_attempts_without_skipping_the_agent(
    room: Room, plan: Plan, context: VerificationContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name, priority in [("first", 2), ("middle", 3), ("last", 4)]:
        _add_optional(plan, context, name, priority, 0)
    calls, substitutions = [], []

    def unresolved(
        room: Room, selection: Plan, trusted: VerificationContext, limits: SolveLimits
    ) -> SolveResult:
        calls.append(limits.max_candidates)
        return SolveResult(
            status="search_limit",
            reason="Authored exhaustion",
            attempts=limits.max_candidates,
            elapsed_s=0,
        )

    def substitute(proposal: Plan, feedback: RecoveryFeedback) -> Plan:
        substitutions.append(feedback)
        return proposal

    monkeypatch.setattr("roomcraft_solver.placement.solve_layout", unresolved)
    result = solve_with_recovery(room, plan, context, _scheduled(), substitute=substitute)
    assert calls == [200, 200, 300, 300]
    assert sum(attempt.result.attempts for attempt in result.attempts) == 1000
    assert [attempt.resolved_by for attempt in result.attempts] == [
        "initial",
        "rule",
        "agent",
        "rule",
    ]
    assert [attempt.removed_item_id for attempt in result.attempts] == [
        None,
        "last",
        None,
        "middle",
    ]
    assert len(substitutions) == 1
    assert result.status == "stopped" and result.feedback.remaining_candidates == 0
    assert all(attempt.result.plan is None for attempt in result.attempts)


def test_round_caps_cannot_increase_a_smaller_total_allowance(
    room: Room, plan: Plan, context: VerificationContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    _add_optional(plan, context, "extra", 2, 0)
    limits = _scheduled().model_copy(update={"max_candidates": 3, "max_recovery_candidates": 2})
    calls = []

    def unresolved(
        room: Room, selection: Plan, trusted: VerificationContext, current: SolveLimits
    ) -> SolveResult:
        calls.append(current.max_candidates)
        return SolveResult(
            status="search_limit",
            reason="Authored exhaustion",
            attempts=current.max_candidates,
            elapsed_s=0,
        )

    def forbidden(proposal: Plan, feedback: RecoveryFeedback) -> Plan:
        pytest.fail("round caps must not buy more total attempts")

    monkeypatch.setattr("roomcraft_solver.placement.solve_layout", unresolved)
    result = solve_with_recovery(room, plan, context, limits, substitute=forbidden)
    assert calls == [3, 2]
    assert result.status == "stopped" and result.feedback.remaining_candidates == 0


def test_substitution_over_its_reserved_allowance_is_discarded_before_request_deadline(
    room: Room, plan: Plan, context: VerificationContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    _oversize(plan, context)
    _add_optional(plan, context, "extra", 2, 0)
    clock, solves = [0.0], []
    monkeypatch.setattr("roomcraft_solver.recovery.monotonic", lambda: clock[0])

    def solve(
        room: Room, selection: Plan, trusted: VerificationContext, limits: SolveLimits
    ) -> SolveResult:
        solves.append(limits)
        return solve_layout(room, selection, trusted, limits)

    def late(proposal: Plan, feedback: RecoveryFeedback) -> Plan:
        clock[0] += feedback.remaining_time_s + 0.01
        proposal.items[0].product_id = "small"
        proposal.items[0].snapshot = context.products["small"]
        return proposal

    monkeypatch.setattr("roomcraft_solver.placement.solve_layout", solve)
    result = solve_with_recovery(room, plan, context, _scheduled(), substitute=late)
    assert clock[0] < 110
    assert len(solves) == 2
    assert result.status == "stopped"
    assert result.attempts[-1].result.status == "timeout"
    assert all(attempt.result.plan is None for attempt in result.attempts)
    assert result.feedback.remaining_time_s > 0


@pytest.mark.parametrize("caps", [[1, 2], [1, 2, 3, 4], [0, 1, 2], [1, True, 2], [1, 1.5, 2]])
def test_round_schedule_requires_three_positive_whole_counts(caps: list[object]) -> None:
    with pytest.raises(ValueError):
        SolveLimits(time_limit_s=10, max_candidates=1, recovery_round_candidates=caps)
