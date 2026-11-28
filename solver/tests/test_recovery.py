"""Synthetic recovery cases; adapters here are explicit test doubles, never product mocks."""

from __future__ import annotations

import pytest

from roomcraft_schema import (
    CatalogueItem,
    Plan,
    Preference,
    RecoveryFeedback,
    Room,
    SolveLimits,
    VerificationContext,
)
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.recovery import solve_with_recovery


@pytest.fixture
def limits() -> SolveLimits:
    return SolveLimits(time_limit_s=5, max_candidates=30)


def _add_optional(
    plan: Plan, context: VerificationContext, name: str, priority: int, price: int = 1000
) -> None:
    snapshot = context.products["test_product"].model_copy(
        update={
            "w_cm": 20,
            "d_cm": 20,
            "front_clearance_cm": 0,
            "price_cents": price,
            "delivery_fee_cents": 0,
        }
    )
    context.products[name] = snapshot
    context.access_sides[name] = ["front"]
    plan.items.append(
        CatalogueItem(
            id=name,
            source="catalogue",
            product_id=name,
            snapshot=snapshot,
            role="optional",
            priority=priority,
        )
    )


def _oversize(plan: Plan, context: VerificationContext) -> None:
    context.products["small"] = context.products["test_product"].model_copy(deep=True)
    large = context.products["test_product"].model_copy(update={"w_cm": 400, "d_cm": 400})
    context.products["test_product"] = large
    plan.items[0].snapshot = large


def test_drops_lowest_priority_optional_first(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits
) -> None:
    _add_optional(plan, context, "lamp", 2, 2000)
    _add_optional(plan, context, "extra", 3)
    context.budget_cents = plan.budget_cents = 13000
    plan.preferences = [Preference(type="near", item="cabinet", target="extra", weight=1)]
    before = plan.model_dump()
    result = solve_with_recovery(room, plan, context, limits)
    assert result.status == "verified", result
    assert [a.resolved_by for a in result.attempts] == ["initial", "rule"]
    assert result.attempts[1].removed_item_id == "extra"
    final = result.attempts[-1].result.plan
    assert {i.id for i in final.items} == {"cabinet", "lamp"}
    assert final.preferences == []
    assert verify_plan(room, final, context).passed
    assert plan.model_dump() == before


def test_no_adapter_returns_structured_substitution_need(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits
) -> None:
    _oversize(plan, context)
    _add_optional(plan, context, "extra", 2, 0)
    result = solve_with_recovery(room, plan, context, limits)
    assert result.status == "needs_substitution"
    assert [a.resolved_by for a in result.attempts] == ["initial", "rule"]
    assert result.feedback.protected_item_ids == ["cabinet"]
    assert result.feedback.removable_item_ids == []
    assert result.feedback.revision_round == 1
    assert result.attempts[-1].result.plan is None


def test_rule_precedes_substitution_and_substitute_is_verified(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits
) -> None:
    _oversize(plan, context)
    _add_optional(plan, context, "extra", 2, 0)
    called = []

    def substitute(proposal: Plan, feedback: RecoveryFeedback) -> Plan:
        called.append(feedback)
        assert [i.id for i in proposal.items] == ["cabinet"]
        assert feedback.revision_round == 1
        proposal.items[0].product_id = "small"
        proposal.items[0].snapshot = context.products["small"]
        return proposal

    result = solve_with_recovery(room, plan, context, limits, substitute=substitute)
    assert result.status == "verified", result
    assert len(called) == 1
    assert [a.resolved_by for a in result.attempts] == ["initial", "rule", "agent"]
    assert result.attempts[-1].result.plan.items[0].product_id == "small"


@pytest.mark.parametrize("mutation", ["remove", "demote", "budget", "fake_product"])
def test_adapter_cannot_relax_requirements(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits, mutation: str
) -> None:
    _oversize(plan, context)

    def substitute(proposal: Plan, feedback: RecoveryFeedback) -> Plan:
        if mutation == "remove":
            proposal.items = []
        elif mutation == "demote":
            proposal.items[0].role = "optional"
        elif mutation == "budget":
            proposal.budget_cents += 1
        else:
            proposal.items[0].snapshot = context.products["small"]
        return proposal

    result = solve_with_recovery(room, plan, context, limits, substitute=substitute)
    assert result.status == "stopped"
    assert result.attempts[-1].result.status == "invalid_input"
    assert all(a.result.plan is None for a in result.attempts)


def test_three_revision_rounds_are_enforced_in_code(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits
) -> None:
    _oversize(plan, context)
    calls = []

    def unchanged(proposal: Plan, feedback: RecoveryFeedback) -> Plan:
        calls.append(feedback.revision_round)
        return proposal

    result = solve_with_recovery(room, plan, context, limits, substitute=unchanged)
    assert result.status == "revision_limit"
    assert calls == [0, 1, 2]
    assert [a.revision_round for a in result.attempts] == [0, 1, 2, 3]
    assert all(a.result.plan is None for a in result.attempts)


def test_required_optional_is_not_dropped(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits
) -> None:
    _add_optional(plan, context, "extra", 2)
    context.required_item_ids.append("extra")
    result = solve_with_recovery(room, plan, context, limits)
    assert result.status == "needs_substitution"
    assert len(result.attempts) == 1
    assert result.feedback.removable_item_ids == []


def test_timeout_does_not_drop_optional_or_call_adapter(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits
) -> None:
    _add_optional(plan, context, "extra", 2, 0)
    limits.time_limit_s = 1e-9

    def forbidden(proposal: Plan, feedback: RecoveryFeedback) -> Plan:
        pytest.fail("resource exhaustion must not invoke the adapter")

    result = solve_with_recovery(room, plan, context, limits, substitute=forbidden)
    assert result.status == "stopped"
    assert len(result.attempts) == 1
    assert result.attempts[0].result.status == "timeout"


def test_late_substitution_cannot_reset_time_budget(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    limits: SolveLimits,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _oversize(plan, context)
    clock = [0.0]
    monkeypatch.setattr("roomcraft_solver.recovery.monotonic", lambda: clock[0])

    def late(proposal: Plan, feedback: RecoveryFeedback) -> Plan:
        clock[0] = limits.time_limit_s + 1
        proposal.items[0].product_id = "small"
        proposal.items[0].snapshot = context.products["small"]
        return proposal

    result = solve_with_recovery(room, plan, context, limits, substitute=late)
    assert result.status == "stopped"
    assert result.attempts[-1].result.status == "timeout"
    assert result.attempts[-1].result.plan is None
