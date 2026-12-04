"""Synthetic tariffs: exact totals, independent checks and selection-dependent thresholds."""

import pytest

from roomcraft_schema import (
    DeliveryContext,
    DeliveryRule,
    ItemPlacement,
    Plan,
    Room,
    SolveLimits,
    VerificationContext,
    compute_input_hash,
)
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.costing import quote_delivery
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.recovery import solve_with_recovery


@pytest.fixture
def order_case(plan: Plan, context: VerificationContext) -> tuple[Plan, VerificationContext]:
    product = context.products["test_product"].model_copy(
        update={"delivery_fee_cents": 0, "delivery_mode": "order"}
    )
    context.products["test_product"] = product
    plan.items[0].snapshot = product
    plan.items.append(
        plan.items[0].model_copy(update={"id": "extra", "priority": 2, "role": "optional"})
    )
    plan.placements.append(ItemPlacement(item="extra", x_cm=200, y_cm=100, rotation=0))
    context.access_sides["extra"] = ["front"]
    context.budget_cents = plan.budget_cents = 23000
    context.delivery = DeliveryContext(
        postal_code="80331",
        rules={
            "test_tariff": DeliveryRule(
                id="test_tariff",
                retailer_id="test_shop",
                postal_codes=["80331"],
                mode="per_order",
                fee_cents=3000,
            )
        },
        product_rule_ids={"test_product": "test_tariff"},
    )
    return plan, context


def test_one_order_fee_for_repeated_product(
    room: Room, order_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = order_case
    plan.delivery = quote_delivery(plan, context)
    assert plan.total_cents() == 23000
    assert len(plan.delivery.orders) == 1
    assert plan.delivery.orders[0].item_ids == ["cabinet", "extra"]
    report = verify_plan(room, plan, context)
    assert report.passed and report.total_cents == 23000


@pytest.mark.parametrize("threshold,fee", [(19999, 0), (20000, 0), (20001, 3000)])
def test_free_delivery_exact_boundary(
    room: Room, order_case: tuple[Plan, VerificationContext], threshold: int, fee: int
) -> None:
    plan, context = order_case
    context.delivery.rules["test_tariff"].free_at_subtotal_cents = threshold
    plan.delivery = quote_delivery(plan, context)
    assert plan.delivery.orders[0].fee_cents == fee
    report = verify_plan(room, plan, context)
    assert report.passed and report.total_cents == 20000 + fee


def test_per_item_tariff_counts_quantity(
    room: Room, order_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = order_case
    context.delivery.rules["test_tariff"].mode = "per_item"
    plan.delivery = quote_delivery(plan, context)
    assert plan.total_cents() == 26000
    report = verify_plan(room, plan, context)
    assert not report.passed and report.total_cents == 26000
    assert any(v.code == "OVER_BUDGET" and v.amount_cents == 3000 for v in report.violations)


def test_separate_fulfilment_groups_sum_fees(
    room: Room, order_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = order_case
    context.products["other_product"] = context.products["test_product"]
    plan.items[1].product_id = "other_product"
    context.delivery.rules["other"] = DeliveryRule(
        id="other",
        retailer_id="other_shop",
        postal_codes=["80331"],
        mode="per_order",
        fee_cents=1000,
    )
    context.delivery.product_rule_ids["other_product"] = "other"
    plan.delivery = quote_delivery(plan, context)
    context.budget_cents = plan.budget_cents = 24000
    assert plan.total_cents() == 24000
    assert verify_plan(room, plan, context).passed


@pytest.mark.parametrize("tamper", ["fee", "subtotal", "destination", "retailer", "omit"])
def test_forged_order_quote_fails_independent_check(
    room: Room, order_case: tuple[Plan, VerificationContext], tamper: str
) -> None:
    plan, context = order_case
    plan.delivery = quote_delivery(plan, context)
    if tamper == "fee":
        plan.delivery.orders[0].fee_cents = 0
    elif tamper == "subtotal":
        plan.delivery.orders[0].subtotal_cents = 0
    elif tamper == "destination":
        plan.delivery.postal_code = "10115"
    elif tamper == "retailer":
        plan.delivery.orders[0].retailer_id = "fake"
    else:
        plan.delivery = None
    report = verify_plan(room, plan, context)
    assert not report.passed and not report.complete
    assert report.total_cents == 23000
    assert "DELIVERY_MISMATCH" in {i.code for i in report.input_issues}


def test_delivery_changes_invalidate_identity(
    room: Room, order_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = order_case
    plan.delivery = quote_delivery(plan, context)
    before = compute_input_hash(plan, room)
    plan.delivery.orders[0].fee_cents += 1
    assert compute_input_hash(plan, room) != before


def test_solver_requotes_candidate_claim(
    room: Room, order_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = order_case
    plan.delivery = quote_delivery(plan, context)
    plan.delivery.orders[0].fee_cents = 0
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=30))
    assert result.status == "verified", result
    assert result.plan.total_cents() == result.report.total_cents == 23000


@pytest.mark.parametrize("budget,status", [(11000, "needs_substitution"), (13000, "verified")])
def test_optional_removal_recomputes_lost_free_shipping(
    room: Room, order_case: tuple[Plan, VerificationContext], budget: int, status: str
) -> None:
    plan, context = order_case
    context.delivery.rules["test_tariff"].free_at_subtotal_cents = 20000
    plan.delivery = quote_delivery(plan, context)
    context.budget_cents = plan.budget_cents = budget
    result = solve_with_recovery(
        room, plan, context, SolveLimits(time_limit_s=5, max_candidates=30)
    )
    assert result.status == status, result
    final = result.attempts[-1].result
    assert final.report.total_cents == 13000
    if budget == 11000:
        assert final.plan is None
        assert any(
            v.code == "OVER_BUDGET" and v.amount_cents == 2000 for v in final.report.violations
        )


def test_unknown_destination_is_not_free_delivery(
    room: Room, order_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = order_case
    context.delivery.postal_code = "10115"
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=30))
    assert result.status == "invalid_input" and result.plan is None


def test_missing_order_context_cannot_fall_back_to_zero_fee(
    room: Room, order_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = order_case
    context.delivery = None
    with pytest.raises(ValueError, match="quotation"):
        plan.total_cents()
    report = verify_plan(room, plan, context)
    assert not report.passed and report.total_cents is None
    assert "DELIVERY_MISMATCH" in {i.code for i in report.input_issues}
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=30))
    assert result.status == "invalid_input" and result.plan is None
