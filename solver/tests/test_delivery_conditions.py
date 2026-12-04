"""Synthetic delivery conditions: independently checked amounts and packed-goods limits."""

import pytest
from test_delivery import order_case as order_case

from roomcraft_schema import Plan, Room, SolveLimits, VerificationContext
from roomcraft_schema.commerce import (
    DeliveryBand,
    DeliveryLimits,
    DeliveryPackage,
    DeliveryProductTerms,
)
from roomcraft_solver.checker import verify_plan
from roomcraft_solver.costing import DeliveryConstraintError, quote_delivery
from roomcraft_solver.placement import solve_layout
from roomcraft_solver.recovery import solve_with_recovery


def _bands(context: VerificationContext) -> None:
    rule = context.delivery.rules["test_tariff"]
    rule.fee_cents = None
    rule.subtotal_bands = [
        DeliveryBand(min_subtotal_cents=0, max_subtotal_cents=20000, fee_cents=1000),
        DeliveryBand(min_subtotal_cents=20000, max_subtotal_cents=30000, fee_cents=3000),
        DeliveryBand(min_subtotal_cents=30000, fee_cents=7000),
    ]


@pytest.mark.parametrize(
    "price,expected", [(9999, 20998), (10000, 23000), (10001, 23002), (15000, 37000)]
)
def test_price_bands_have_exact_boundaries(
    room: Room, order_case: tuple[Plan, VerificationContext], price: int, expected: int
) -> None:
    plan, context = order_case
    _bands(context)
    context.products["test_product"].price_cents = price
    for item in plan.items:
        item.snapshot.price_cents = price
    context.budget_cents = plan.budget_cents = expected
    plan.delivery = quote_delivery(plan, context)
    assert plan.total_cents() == expected
    checked = verify_plan(room, plan, context)
    assert checked.passed and checked.total_cents == expected


def test_reference_value_and_surcharges_do_not_replace_discounted_purchase_total(
    room: Room, order_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = order_case
    _bands(context)
    rule = context.delivery.rules["test_tariff"]
    rule.subtotal_basis = "reference"
    rule.product_surcharges = True
    context.delivery.product_terms["test_product"] = DeliveryProductTerms(
        reference_price_cents=15000, surcharge_cents=200
    )
    context.budget_cents = plan.budget_cents = 27400
    plan.delivery = quote_delivery(plan, context)
    order = plan.delivery.orders[0]
    assert (
        order.subtotal_cents,
        order.tariff_subtotal_cents,
        order.surcharge_cents,
        order.fee_cents,
    ) == (20000, 30000, 400, 7400)
    report = verify_plan(room, plan, context)
    assert report.passed and report.total_cents == 27400
    order.tariff_subtotal_cents = 20000
    assert not verify_plan(room, plan, context).passed


def test_free_base_shipping_does_not_waive_product_surcharges(
    room: Room, order_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = order_case
    rule = context.delivery.rules["test_tariff"]
    rule.free_at_subtotal_cents = 20000
    rule.product_surcharges = True
    context.delivery.product_terms["test_product"] = DeliveryProductTerms(surcharge_cents=75)
    plan.delivery = quote_delivery(plan, context)
    assert plan.total_cents() == 20150
    assert verify_plan(room, plan, context).passed


@pytest.mark.parametrize(
    "missing", ["reference", "surcharge", "packages", "low_reference", "band_gap"]
)
def test_unknown_or_inapplicable_terms_never_fall_back_to_flat_or_free(
    room: Room, order_case: tuple[Plan, VerificationContext], missing: str
) -> None:
    plan, context = order_case
    plan.delivery = quote_delivery(plan, context)
    rule = context.delivery.rules["test_tariff"]
    if missing == "reference":
        rule.subtotal_basis = "reference"
    elif missing == "surcharge":
        rule.product_surcharges = True
    elif missing == "packages":
        rule.limits = DeliveryLimits(max_order_weight_g=100000)
    elif missing == "low_reference":
        rule.subtotal_basis = "reference"
        context.delivery.product_terms["test_product"] = DeliveryProductTerms(
            reference_price_cents=9999
        )
    else:
        rule.fee_cents = None
        rule.subtotal_bands = [DeliveryBand(min_subtotal_cents=20001, fee_cents=1000)]
    with pytest.raises(ValueError):
        quote_delivery(plan, context)
    report = verify_plan(room, plan, context)
    assert not report.passed and report.total_cents is None
    assert "DELIVERY_MISMATCH" in {i.code for i in report.input_issues}
    result = solve_layout(room, plan, context, SolveLimits(time_limit_s=5, max_candidates=30))
    assert result.status == "invalid_input" and result.plan is None


LIMITS = [
    ("max_package_weight_g", 5000),
    ("max_package_volume_cm3", 24000),
    ("max_package_length_cm", 40),
    ("max_order_weight_g", 20000),
    ("max_order_volume_cm3", 96000),
]


@pytest.mark.parametrize("field,boundary", LIMITS)
@pytest.mark.parametrize("delta", [0, -1])
def test_package_and_order_limits_include_boundary_and_count_both_quantities(
    room: Room, order_case: tuple[Plan, VerificationContext], field: str, boundary: int, delta: int
) -> None:
    plan, context = order_case
    plan.delivery = quote_delivery(plan, context)
    context.delivery.product_terms["test_product"] = DeliveryProductTerms(
        packages=[
            DeliveryPackage(w_cm=40, d_cm=30, h_cm=20, weight_g=5000, quantity=2),
        ]
    )
    context.delivery.rules["test_tariff"].limits = DeliveryLimits(**{field: boundary + delta})
    if delta:
        with pytest.raises(DeliveryConstraintError):
            quote_delivery(plan, context)
        report = verify_plan(
            room, plan, context
        )  # The independent checker sees the old valid quote.
        assert not report.passed and report.total_cents is None
    else:
        plan.delivery = quote_delivery(plan, context)
        assert verify_plan(room, plan, context).passed


@pytest.mark.parametrize(
    "dimensions,allowed", [((20, 40, 30), True), ((40, 20, 30), True), ((40, 40, 10), False)]
)
def test_package_rotation_matches_every_axis_not_only_longest_side(
    room: Room,
    order_case: tuple[Plan, VerificationContext],
    dimensions: tuple[int, int, int],
    allowed: bool,
) -> None:
    plan, context = order_case
    plan.delivery = quote_delivery(plan, context)
    context.delivery.rules["test_tariff"].limits = DeliveryLimits(
        max_package_dimensions_cm=(30, 20, 40)
    )
    context.delivery.product_terms["test_product"] = DeliveryProductTerms(
        packages=[
            DeliveryPackage(w_cm=dimensions[0], d_cm=dimensions[1], h_cm=dimensions[2], weight_g=1),
        ]
    )
    if allowed:
        plan.delivery = quote_delivery(plan, context)
        assert verify_plan(room, plan, context).passed
    else:
        with pytest.raises(DeliveryConstraintError):
            quote_delivery(plan, context)
        assert not verify_plan(room, plan, context).passed


def test_optional_removal_requotes_lower_band(
    room: Room, order_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = order_case
    _bands(context)
    context.budget_cents = plan.budget_cents = 11000
    result = solve_with_recovery(
        room, plan, context, SolveLimits(time_limit_s=5, max_candidates=30)
    )
    assert result.status == "verified"
    assert len(result.attempts) == 2 and result.attempts[-1].resolved_by == "rule"
    assert result.attempts[-1].result.report.total_cents == 11000


def test_optional_removal_can_resolve_order_weight_limit(
    room: Room, order_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = order_case
    context.delivery.rules["test_tariff"].limits = DeliveryLimits(max_order_weight_g=10000)
    context.delivery.product_terms["test_product"] = DeliveryProductTerms(
        packages=[
            DeliveryPackage(w_cm=40, d_cm=30, h_cm=20, weight_g=10000),
        ]
    )
    result = solve_with_recovery(
        room, plan, context, SolveLimits(time_limit_s=5, max_candidates=30)
    )
    assert result.status == "verified"
    assert result.attempts[0].result.status == "infeasible"
    final = result.attempts[-1].result
    assert len(final.plan.items) == 1 and final.report.total_cents == 13000
    assert verify_plan(room, final.plan, context).passed


def test_changed_package_terms_invalidate_a_previously_verified_result(
    room: Room, order_case: tuple[Plan, VerificationContext]
) -> None:
    from roomcraft_solver.checker import report_is_current

    plan, context = order_case
    rule = context.delivery.rules["test_tariff"]
    rule.limits = DeliveryLimits(max_order_weight_g=20000)
    terms = DeliveryProductTerms(packages=[DeliveryPackage(w_cm=1, d_cm=1, h_cm=1, weight_g=10000)])
    context.delivery.product_terms["test_product"] = terms
    plan.delivery = quote_delivery(plan, context)
    report = verify_plan(room, plan, context)
    assert report.passed and report_is_current(report, room, plan, context)
    terms.packages[0].weight_g += 1
    assert not report_is_current(report, room, plan, context)
    assert not verify_plan(room, plan, context).passed
