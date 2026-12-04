"""Authored generic tariffs with independent order-level destination reconstruction."""

import pytest
from test_delivery import order_case as order_case
from test_delivery_exact_basket import basket_case as basket_case

from roomcraft_schema import Plan, Room, VerificationContext
from roomcraft_schema.commerce import (
    DeliveryBand,
    DeliveryContext,
    DeliveryLimits,
    DeliveryPackage,
    DeliveryProductTerms,
)
from roomcraft_solver.checker import context_hash, report_is_current, verify_plan
from roomcraft_solver.checker_budget import check_budget_inputs
from roomcraft_solver.costing import DeliveryConstraintError, quote_delivery


def _country(context: VerificationContext, postcode: str = "12345") -> None:
    rule = context.delivery.rules["test_tariff"]
    rule.country_scope = "DE"
    rule.postal_codes = []
    rule.postal_code_surcharges = {"12345": 777}
    context.delivery.postal_code = postcode
    context.budget_cents = 30000


@pytest.mark.parametrize(
    "postcode,extra", [("80331", 0), ("10115", 0), ("20095", 0), ("12345", 777)]
)
def test_country_tariff_and_destination_extra_apply_once_for_repeated_products(
    room: Room, order_case: tuple[Plan, VerificationContext], postcode: str, extra: int
) -> None:
    plan, context = order_case
    _country(context, postcode)
    plan.budget_cents = context.budget_cents
    plan.delivery = quote_delivery(plan, context)
    assert len(plan.delivery.orders) == 1
    assert plan.delivery.orders[0].fee_cents == 3000 + extra
    assert plan.delivery.orders[0].surcharge_cents == extra
    report = verify_plan(room, plan, context)
    assert report.passed and report.total_cents == 23000 + extra


def test_reference_bands_product_extras_and_package_ceiling_still_apply(
    room: Room, order_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = order_case
    _country(context)
    plan.budget_cents = context.budget_cents
    rule = context.delivery.rules["test_tariff"]
    rule.fee_cents = None
    rule.subtotal_basis = "reference"
    rule.subtotal_bands = [
        DeliveryBand(min_subtotal_cents=0, max_subtotal_cents=24000, fee_cents=300),
        DeliveryBand(min_subtotal_cents=24000, fee_cents=500),
    ]
    rule.product_surcharges = True
    rule.limits = DeliveryLimits(max_order_weight_g=2000)
    context.delivery.product_terms["test_product"] = DeliveryProductTerms(
        reference_price_cents=12000,
        surcharge_cents=13,
        packages=[DeliveryPackage(w_cm=10, d_cm=10, h_cm=10, weight_g=500, quantity=2)],
    )
    plan.delivery = quote_delivery(plan, context)
    order = plan.delivery.orders[0]
    assert (
        order.subtotal_cents,
        order.tariff_subtotal_cents,
        order.surcharge_cents,
        order.fee_cents,
    ) == (20000, 24000, 803, 1303)
    assert verify_plan(room, plan, context).total_cents == 21303
    rule.limits.max_order_weight_g = 1999
    with pytest.raises(DeliveryConstraintError):
        quote_delivery(plan, context)
    assert check_budget_inputs(plan, context)[0] is None


def test_free_base_fee_does_not_waive_postcode_or_product_extras(
    order_case: tuple[Plan, VerificationContext],
) -> None:
    plan, context = order_case
    _country(context)
    rule = context.delivery.rules["test_tariff"]
    rule.free_at_subtotal_cents = 20000
    rule.product_surcharges = True
    context.delivery.product_terms["test_product"] = DeliveryProductTerms(surcharge_cents=13)
    plan.delivery = quote_delivery(plan, context)
    assert plan.delivery.orders[0].fee_cents == 803
    assert check_budget_inputs(plan, context) == (20803, [])


def test_surcharge_once_across_multiple_products_and_assembly_units(
    basket_case: tuple[Plan, VerificationContext],
) -> None:
    plan, context = basket_case
    rule = context.delivery.rules["basket_quote"]
    rule.exact_basket = None
    rule.country_scope = "DE"
    rule.postal_codes = []
    rule.postal_code_surcharges = {"12345": 777}
    rule.product_surcharges = True
    rule.fee_cents = 3000
    context.delivery.postal_code = "12345"
    assembly = context.products["frame_sku"]
    assembly.purchase_lines[-1].quantity = 2
    assembly.price_cents = 17500
    for item in plan.items:
        snapshot = context.products[item.product_id]
        if snapshot.purchase_lines:
            for line in snapshot.purchase_lines:
                line.delivery_terms = DeliveryProductTerms(surcharge_cents=13)
        else:
            context.delivery.product_terms[item.product_id] = DeliveryProductTerms(
                surcharge_cents=13
            )
        item.snapshot = snapshot.model_copy(deep=True)
    plan.delivery = quote_delivery(plan, context)
    order = plan.delivery.orders[0]
    assert order.subtotal_cents == 22499
    assert order.surcharge_cents == 777 + 6 * 13
    assert order.fee_cents == 3855
    assert check_budget_inputs(plan, context) == (26354, [])


@pytest.mark.parametrize("field", ["fee_cents", "surcharge_cents"])
def test_independent_checker_rejects_forged_extras_without_calling_quotation(
    order_case: tuple[Plan, VerificationContext], field: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    plan, context = order_case
    _country(context)
    plan.delivery = quote_delivery(plan, context)
    setattr(plan.delivery.orders[0], field, getattr(plan.delivery.orders[0], field) - 1)

    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("Independent budget checking cannot call the quote function.")

    monkeypatch.setattr("roomcraft_solver.costing.quote_delivery", forbidden)
    total, issues = check_budget_inputs(plan, context)
    assert total == 23777
    assert any(i.code == "DELIVERY_MISMATCH" for i in issues)


def test_listed_destination_scope_remains_restricted(
    order_case: tuple[Plan, VerificationContext],
) -> None:
    plan, context = order_case
    plan.delivery = quote_delivery(plan, context)
    context.delivery.postal_code = "10115"
    with pytest.raises(ValueError, match="destination"):
        quote_delivery(plan, context)
    assert any(i.code == "DELIVERY_MISMATCH" for i in check_budget_inputs(plan, context)[1])


def test_scope_and_fee_changes_invalidate_prior_results(
    room: Room, order_case: tuple[Plan, VerificationContext]
) -> None:
    plan, context = order_case
    plan.delivery = quote_delivery(plan, context)
    report = verify_plan(room, plan, context)
    original = context_hash(context)
    rule = context.delivery.rules["test_tariff"]
    rule.country_scope = None
    rule.postal_code_surcharges = {}
    assert context_hash(context) == original
    assert report_is_current(report, room, plan, context)
    rule.country_scope = "DE"
    rule.postal_codes = []
    assert context_hash(context) != original
    assert not report_is_current(report, room, plan, context)
    original = context_hash(context)
    rule.postal_code_surcharges = {"80331": 0}
    assert context_hash(context) != original


def test_self_transport_has_no_tariff_or_destination_extras(
    order_case: tuple[Plan, VerificationContext],
) -> None:
    plan, context = order_case
    context.delivery = DeliveryContext(
        postal_code="12345",
        rules={},
        product_rule_ids={},
        fulfilment_mode="self_transport",
        pickup_store_id="planned_store",
    )
    plan.delivery = quote_delivery(plan, context)
    assert plan.delivery.orders == []
    assert plan.delivery.product_subtotal_cents == 20000
    assert check_budget_inputs(plan, context) == (20000, [])


@pytest.mark.parametrize("mode,base_fee", [("per_order", 3000), ("per_item", 6000)])
@pytest.mark.parametrize("country", [False, True])
def test_postcode_extra_is_once_even_when_base_tariff_is_per_unit(
    order_case: tuple[Plan, VerificationContext], mode: str, base_fee: int, country: bool
) -> None:
    plan, context = order_case
    rule = context.delivery.rules["test_tariff"]
    rule.mode = mode
    rule.postal_code_surcharges = {"80331": 777}
    if country:
        rule.country_scope = "DE"
        rule.postal_codes = []
    plan.delivery = quote_delivery(plan, context)
    assert plan.delivery.orders[0].fee_cents == base_fee + 777
    assert plan.delivery.orders[0].surcharge_cents == 777
    assert check_budget_inputs(plan, context) == (20000 + base_fee + 777, [])
