"""Synthetic recovery cases; adapters here are explicit test doubles, never product mocks."""

from __future__ import annotations

import pytest

from roomcraft_schema import (
    CatalogueItem,
    ItemPlacement,
    OwnedItem,
    OwnedRef,
    Plan,
    Preference,
    RecoveryFeedback,
    Room,
    SolveLimits,
    SolveResult,
    VerificationContext,
)
from roomcraft_schema.commerce import DeliveryContext, DeliveryRule, FulfilmentMode
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.placement import solve_layout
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


def test_initial_solve_keeps_fitting_optional_items_with_full_candidate_budget(
    room: Room, plan: Plan, context: VerificationContext
) -> None:
    _add_optional(plan, context, "opt1", 2, 0)
    _add_optional(plan, context, "opt2", 3, 0)
    for item in plan.items[1:]:
        snapshot = context.products[item.product_id]
        snapshot.w_cm, snapshot.d_cm, snapshot.front_clearance_cm = 150, 100, 20
        item.snapshot = snapshot.model_copy(deep=True)
    limits = SolveLimits(time_limit_s=5, max_candidates=20)
    standalone = solve_layout(room, plan, context, limits)
    assert standalone.status == "verified", standalone
    # This real search needs more work than the old one-quarter allowance.
    assert 5 < standalone.attempts <= limits.max_candidates
    recovered = solve_with_recovery(room, plan, context, limits)
    assert recovered.status == "verified", recovered
    assert len(recovered.attempts) == 1
    final = recovered.attempts[0].result.plan
    assert {item.id for item in final.items} == {"cabinet", "opt1", "opt2"}
    assert recovered.attempts[0].result.attempts == standalone.attempts
    assert verify_plan(room, final, context).passed


@pytest.mark.parametrize("extra_candidates,expected", [(0, "stopped"), (5, "verified")])
def test_bounded_reserve_recovers_after_real_candidate_exhaustion(
    room: Room, plan: Plan, context: VerificationContext, extra_candidates: int, expected: str
) -> None:
    for name, priority in [("opt1", 2), ("opt2", 3)]:
        _add_optional(plan, context, name, priority, 0)
        snapshot = context.products[name]
        snapshot.w_cm, snapshot.d_cm, snapshot.front_clearance_cm = 150, 100, 20
        plan.items[-1].snapshot = snapshot.model_copy(deep=True)
    limits = SolveLimits(time_limit_s=5, max_candidates=5, max_recovery_candidates=extra_candidates)
    result = solve_with_recovery(room, plan, context, limits)
    assert result.status == expected, result
    assert result.attempts[0].result.status == "search_limit"
    assert result.attempts[0].result.attempts == limits.max_candidates
    assert result.attempts[0].result.conflicts == []  # Exhaustion is not proven infeasibility.
    assert sum(a.result.attempts for a in result.attempts) <= 5 + extra_candidates
    if extra_candidates:
        assert [a.removed_item_id for a in result.attempts] == [None, "opt2"]
        final = result.attempts[-1].result.plan
        assert {i.id for i in final.items} == {"cabinet", "opt1"}
        assert verify_plan(room, final, context).passed
    else:
        assert len(result.attempts) == 1 and result.feedback.remaining_candidates == 0


def test_recovery_reserve_is_shared_and_does_not_reset_after_removal(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    _add_optional(plan, context, "first", 2, 0)
    _add_optional(plan, context, "last", 3, 0)
    limits = SolveLimits(time_limit_s=5, max_candidates=3, max_recovery_candidates=2)
    calls = []

    def crowded(
        room: Room, selection: Plan, trusted: VerificationContext, current: SolveLimits
    ) -> SolveResult:
        calls.append((current.max_candidates, {i.id for i in selection.items}))
        return SolveResult(
            status="search_limit",
            reason="Authored candidate exhaustion",
            attempts=current.max_candidates,
            elapsed_s=0,
        )

    def forbidden(proposal: Plan, feedback: RecoveryFeedback) -> Plan:
        pytest.fail("exhausted total allowance must stop before substitution")

    monkeypatch.setattr("roomcraft_solver.placement.solve_layout", crowded)
    result = solve_with_recovery(room, plan, context, limits, substitute=forbidden)
    assert result.status == "stopped"
    assert calls == [(3, {"cabinet", "first", "last"}), (2, {"cabinet", "first"})]
    assert sum(a.result.attempts for a in result.attempts) == 5
    assert result.feedback.remaining_candidates == 0
    assert result.feedback.reason.startswith("Feasibility is unknown (search_limit):")


def test_recovery_reserve_does_not_extend_the_request_deadline(
    room: Room, plan: Plan, context: VerificationContext, monkeypatch: pytest.MonkeyPatch
) -> None:
    _add_optional(plan, context, "extra", 2, 0)
    limits = SolveLimits(time_limit_s=5, max_candidates=3, max_recovery_candidates=2)
    clock, calls = [0.0], []
    monkeypatch.setattr("roomcraft_solver.recovery.monotonic", lambda: clock[0])

    def late(
        room: Room, selection: Plan, trusted: VerificationContext, current: SolveLimits
    ) -> SolveResult:
        calls.append(current)
        clock[0] += current.time_limit_s
        return SolveResult(status="timeout", reason="deadline", attempts=1, elapsed_s=5)

    def forbidden(proposal: Plan, feedback: RecoveryFeedback) -> Plan:
        pytest.fail("recovery candidates cannot buy more elapsed time")

    monkeypatch.setattr("roomcraft_solver.placement.solve_layout", late)
    result = solve_with_recovery(room, plan, context, limits, substitute=forbidden)
    assert result.status == "stopped" and len(calls) == len(result.attempts) == 1
    assert result.feedback.remaining_time_s == 0 and result.feedback.remaining_candidates == 4
    assert result.attempts[0].removed_item_id is None


@pytest.mark.parametrize("bad", [-1, 0.5, True])
def test_recovery_candidates_require_a_nonnegative_whole_count(bad: object) -> None:
    with pytest.raises(ValueError):
        SolveLimits(time_limit_s=5, max_candidates=3, max_recovery_candidates=bad)


@pytest.mark.parametrize("round_caps", [None, [200, 300, 300]])
def test_reserve_removal_preserves_must_have_required_pinned_and_owned_items(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    monkeypatch: pytest.MonkeyPatch,
    round_caps: list[int] | None,
) -> None:
    for name, priority in [("required", 2), ("pinned", 3), ("optional", 4)]:
        _add_optional(plan, context, name, priority, 0)
    context.required_item_ids.append("required")
    plan.items[2].pinned = True
    context.pinned_placements = [ItemPlacement(item="pinned", x_cm=200, y_cm=200, rotation=0)]
    context.pinned_product_ids = {"pinned": "pinned"}
    room.owned_items = [
        OwnedItem(
            id="owned",
            label="Existing piece",
            w_cm=20,
            d_cm=20,
            height_cm=50,
            mode="place_anywhere",
        )
    ]
    plan.items.append(OwnedRef(id="kept", source="owned", owned_item_id="owned"))
    context.access_sides["kept"] = ["front"]
    limits = SolveLimits(
        time_limit_s=5,
        max_candidates=3,
        max_recovery_candidates=5,
        recovery_round_candidates=round_caps,
    )
    calls = []

    def first_exhausted(
        room: Room, selection: Plan, trusted: VerificationContext, current: SolveLimits
    ) -> SolveResult:
        calls.append(True)
        if len(calls) == 1:
            return SolveResult(
                status="search_limit", reason="Authored exhaustion", attempts=3, elapsed_s=0
            )
        return solve_layout(room, selection, trusted, current)

    monkeypatch.setattr("roomcraft_solver.placement.solve_layout", first_exhausted)
    result = solve_with_recovery(room, plan, context, limits)
    assert result.status == "verified", result
    assert [a.removed_item_id for a in result.attempts] == [None, "optional"]
    final = result.attempts[-1].result.plan
    assert {i.id for i in final.items} == {"cabinet", "required", "pinned", "kept"}
    assert context.pinned_placements[0] in final.placements
    assert verify_plan(room, final, context).passed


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


@pytest.mark.parametrize(
    "mode,status",
    [
        ("unavailable", "invalid_input"),
        ("missing", "invalid_input"),
        ("whole_context", "invalid_input"),
        ("invalid_context", "invalid_input"),
        ("destination", "invalid_input"),
        ("exception", "error"),
        ("mutate", "error"),
    ],
)
def test_delivery_callback_failure_stops_safely_before_solver(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    limits: SolveLimits,
    monkeypatch: pytest.MonkeyPatch,
    mode: str,
    status: str,
) -> None:
    if mode == "destination":
        context.delivery = DeliveryContext(postal_code="80331", rules={}, product_rule_ids={})
    original = room.model_dump_json(), plan.model_dump_json(), context.model_dump_json()
    calls = []

    def resolve(proposal: Plan, remaining: float) -> object:
        calls.append(remaining)
        if mode == "unavailable":
            raise ValueError("untrusted quotation text 999")
        if mode == "exception":
            raise RuntimeError("untrusted provider text 999")
        if mode == "whole_context":
            return context.model_copy(update={"budget_cents": 999999})
        if mode == "missing":
            return None
        returned = DeliveryContext(postal_code="80331", rules={}, product_rule_ids={})
        if mode == "invalid_context":
            returned.product_rule_ids["test_product"] = "unknown_rule"
        elif mode == "destination":
            returned.postal_code = "99999"
        else:
            proposal.budget_cents += 10000
        return returned

    def forbidden(*_: object) -> SolveResult:
        pytest.fail("invalid delivery callback must stop before solving or substitution")

    monkeypatch.setattr("roomcraft_solver.placement.solve_layout", forbidden)
    result = solve_with_recovery(
        room, plan, context, limits, substitute=forbidden, delivery_resolver=resolve
    )
    assert result.status == "stopped" and len(result.attempts) == len(calls) == 1
    assert result.attempts[0].resolved_by == "initial"
    assert result.attempts[0].result.status == status
    assert result.attempts[0].result.plan is None and result.attempts[0].result.attempts == 0
    assert "untrusted" not in result.model_dump_json()
    assert original == (room.model_dump_json(), plan.model_dump_json(), context.model_dump_json())


@pytest.mark.parametrize(
    "original_mode,original_store,resolved_mode,resolved_store",
    [
        ("delivery", None, "self_transport", None),
        ("self_transport", None, "delivery", None),
        ("self_transport", "store_a", "self_transport", "store_b"),
        ("self_transport", "store_a", "self_transport", None),
        ("self_transport", None, "self_transport", "store_a"),
        ("delivery", None, "delivery", None),
        ("self_transport", None, "self_transport", None),
        ("self_transport", "store_a", "self_transport", "store_a"),
    ],
)
def test_recovery_preserves_user_fulfilment_choice(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    limits: SolveLimits,
    original_mode: FulfilmentMode,
    original_store: str | None,
    resolved_mode: FulfilmentMode,
    resolved_store: str | None,
) -> None:
    def delivery(mode: FulfilmentMode, store: str | None) -> DeliveryContext:
        rule = DeliveryRule(
            id="tariff",
            retailer_id="synthetic_shop",
            postal_codes=["80331"],
            mode="per_order",
            fee_cents=1000,
        )
        return DeliveryContext(
            postal_code="80331",
            rules={rule.id: rule} if mode == "delivery" else {},
            product_rule_ids={"test_product": rule.id} if mode == "delivery" else {},
            fulfilment_mode=mode,
            pickup_store_id=store,
        )

    context.products["test_product"].delivery_mode = "order"
    context.products["test_product"].delivery_fee_cents = 0
    plan.items[0].snapshot = context.products["test_product"].model_copy(deep=True)
    context.delivery = delivery(original_mode, original_store)
    before = room.model_dump_json(), plan.model_dump_json(), context.model_dump_json()
    result = solve_with_recovery(
        room,
        plan,
        context,
        limits,
        delivery_resolver=lambda _, remaining: delivery(resolved_mode, resolved_store),
    )
    unchanged = (original_mode, original_store) == (resolved_mode, resolved_store)
    if unchanged:
        assert result.status == "verified"
        assert verify_plan(room, result.attempts[-1].result.plan, context).passed
    else:
        assert result.status == "stopped"
        assert result.attempts[0].result.status == "invalid_input"
        assert result.attempts[0].result.plan is None
        assert result.attempts[0].result.attempts == 0
    assert before == (room.model_dump_json(), plan.model_dump_json(), context.model_dump_json())


@pytest.mark.parametrize("raises", [False, True])
def test_late_delivery_cannot_release_plan_or_reset_deadline(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    limits: SolveLimits,
    monkeypatch: pytest.MonkeyPatch,
    raises: bool,
) -> None:
    clock = [0.0]
    monkeypatch.setattr("roomcraft_solver.recovery.monotonic", lambda: clock[0])

    def resolve(proposal: Plan, remaining: float) -> DeliveryContext:
        assert remaining == limits.time_limit_s
        clock[0] = limits.time_limit_s
        if raises:
            raise ValueError("expired quotation")
        return DeliveryContext(postal_code="80331", rules={}, product_rule_ids={})

    def forbidden(*_: object) -> SolveResult:
        pytest.fail("late callback must stop before solver")

    monkeypatch.setattr("roomcraft_solver.placement.solve_layout", forbidden)
    result = solve_with_recovery(room, plan, context, limits, delivery_resolver=resolve)
    assert result.status == "stopped" and len(result.attempts) == 1
    assert result.attempts[0].result.status == "timeout"
    assert result.attempts[0].result.elapsed_s == limits.time_limit_s
    assert result.feedback.remaining_time_s == 0


def test_delivery_time_and_candidate_budget_are_shared_across_attempts(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    limits: SolveLimits,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    clock, callbacks, solves = [0.0], [], []
    limits.max_candidates = 3
    monkeypatch.setattr("roomcraft_solver.recovery.monotonic", lambda: clock[0])

    def resolve(proposal: Plan, remaining: float) -> DeliveryContext:
        callbacks.append(remaining)
        clock[0] += 0.5
        return DeliveryContext(postal_code="80331", rules={}, product_rule_ids={})

    def solve(
        room: Room, selection: Plan, trusted: VerificationContext, current_limits: SolveLimits
    ) -> SolveResult:
        solves.append(current_limits)
        assert trusted.model_dump(exclude={"delivery"}) == context.model_dump(exclude={"delivery"})
        clock[0] += 0.1
        return SolveResult(
            status="infeasible" if len(solves) == 1 else "search_limit",
            reason="Authored resource test",
            elapsed_s=0.1,
            attempts=min(2, current_limits.max_candidates),
        )

    monkeypatch.setattr("roomcraft_solver.placement.solve_layout", solve)
    result = solve_with_recovery(
        room,
        plan,
        context,
        limits,
        delivery_resolver=resolve,
        substitute=lambda proposal, _: proposal,
    )
    assert result.status == "stopped"
    assert "Request resource budget exhausted before revision." in result.feedback.reason
    assert len(callbacks) == len(solves) == 2
    assert [s.time_limit_s for s in solves] == pytest.approx([4.5, 3.9])
    assert [s.max_candidates for s in solves] == [3, 1]
    assert sum(a.result.attempts for a in result.attempts) == 3
    assert [a.revision_round for a in result.attempts] == [0, 1]


@pytest.mark.parametrize("unresolved", ["search_limit", "timeout"])
def test_exhausted_search_cannot_drop_optional_or_call_adapter(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    limits: SolveLimits,
    monkeypatch: pytest.MonkeyPatch,
    unresolved: str,
) -> None:
    _add_optional(plan, context, "first", 2, 0)
    _add_optional(plan, context, "last", 3, 0)
    clock = [0.0]
    calls = []
    monkeypatch.setattr("roomcraft_solver.recovery.monotonic", lambda: clock[0])

    def crowded(
        room: Room, selection: Plan, trusted: VerificationContext, attempt_limits: SolveLimits
    ) -> SolveResult:
        calls.append(attempt_limits)
        if unresolved == "timeout":
            clock[0] += attempt_limits.time_limit_s
        return SolveResult(
            status=unresolved,
            attempts=attempt_limits.max_candidates if unresolved == "search_limit" else 0,
            elapsed_s=attempt_limits.time_limit_s if unresolved == "timeout" else 0.01,
            reason="Not found within limits.",
        )

    def forbidden(proposal: Plan, feedback: RecoveryFeedback) -> Plan:
        pytest.fail("exhausted request must stop before substitution")

    monkeypatch.setattr("roomcraft_solver.placement.solve_layout", crowded)
    result = solve_with_recovery(room, plan, context, limits, substitute=forbidden)
    assert result.status == "stopped"
    assert len(calls) == len(result.attempts) == 1
    assert calls[0].max_candidates == limits.max_candidates
    assert calls[0].time_limit_s == limits.time_limit_s
    assert result.feedback.removable_item_ids == ["last", "first"]
    assert result.attempts[0].removed_item_id is None
    assert result.attempts[0].result.plan is None
    assert sum(a.result.attempts for a in result.attempts) <= limits.max_candidates
    assert result.attempts[0].result.conflicts == []
    assert result.feedback.reason.startswith(f"Feasibility is unknown ({unresolved}):")
    if unresolved == "timeout":
        assert result.feedback.remaining_time_s == 0
    else:
        assert result.feedback.remaining_candidates == 0


def test_no_adapter_can_remove_three_optional_items_after_proven_failures(
    room: Room, plan: Plan, context: VerificationContext, limits: SolveLimits
) -> None:
    for name, priority in [("first", 2), ("middle", 3), ("last", 4)]:
        _add_optional(plan, context, name, priority)
    result = solve_with_recovery(room, plan, context, limits)
    assert result.status == "verified"
    assert [a.removed_item_id for a in result.attempts] == [None, "last", "middle", "first"]
    assert all(a.result.status == "infeasible" for a in result.attempts[:3])
    assert all(a.result.conflicts[0].code == "OVER_BUDGET" for a in result.attempts[:3])
    assert {i.id for i in result.attempts[-1].result.plan.items} == {"cabinet"}
    assert verify_plan(room, result.attempts[-1].result.plan, context).passed


@pytest.mark.parametrize("unresolved", ["search_limit", "timeout"])
def test_substitution_after_early_unresolved_result_is_labelled_unknown(
    room: Room,
    plan: Plan,
    context: VerificationContext,
    limits: SolveLimits,
    monkeypatch: pytest.MonkeyPatch,
    unresolved: str,
) -> None:
    clock = [0.0]
    monkeypatch.setattr("roomcraft_solver.recovery.monotonic", lambda: clock[0])

    def early_unresolved(*_: object) -> SolveResult:
        # Grid-policy rejection or early CP-SAT UNKNOWN need not spend all request work.
        clock[0] += 0.1
        return SolveResult(
            status=unresolved, reason="Early unresolved result.", attempts=0, elapsed_s=0.1
        )

    calls = []

    def substitute(proposal: Plan, feedback: RecoveryFeedback) -> None:
        calls.append(feedback)
        assert feedback.reason.startswith(f"Feasibility is unknown ({unresolved}):")
        assert feedback.violations == []
        assert feedback.remaining_time_s == pytest.approx(4.9)
        assert feedback.remaining_candidates == limits.max_candidates
        return None

    monkeypatch.setattr("roomcraft_solver.placement.solve_layout", early_unresolved)
    result = solve_with_recovery(room, plan, context, limits, substitute=substitute)
    assert len(calls) == 1
    assert result.status == "stopped"
    assert result.attempts[-1].result.status == unresolved
    assert result.feedback.reason.startswith(f"Feasibility is unknown ({unresolved}):")
