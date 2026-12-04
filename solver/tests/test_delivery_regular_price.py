"""Ordinary full-price tariff restrictions and independent budget boundaries."""

import pytest
from pydantic import ValidationError
from test_delivery import order_case as order_case

from roomcraft_schema import Plan, VerificationContext
from roomcraft_schema.commerce import DeliveryBand, DeliveryProductTerms, DeliveryRule
from roomcraft_solver.checker_budget import check_budget_inputs
from roomcraft_solver.costing import quote_delivery


def _regular(context: VerificationContext) -> DeliveryRule:
    rule = context.delivery.rules["test_tariff"]
    rule.subtotal_basis = "reference"
    rule.regular_price_only = True
    context.delivery.product_terms["test_product"] = DeliveryProductTerms(
        reference_price_cents=context.products["test_product"].price_cents
    )
    return rule


def test_ordinary_reference_price_is_allowed_for_repeated_units(
    order_case: tuple[Plan, VerificationContext],
) -> None:
    plan, context = order_case
    _regular(context)
    plan.delivery = quote_delivery(plan, context)
    assert plan.delivery.orders[0].tariff_subtotal_cents == 20000
    assert check_budget_inputs(plan, context) == (23000, [])


def test_discounted_purchase_cannot_inherit_a_regular_only_tariff(
    order_case: tuple[Plan, VerificationContext],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    plan, context = order_case
    rule = _regular(context)
    context.delivery.product_terms["test_product"].reference_price_cents = 10001
    rule.regular_price_only = False
    plan.delivery = quote_delivery(plan, context)
    assert check_budget_inputs(plan, context) == (23000, [])
    rule.regular_price_only = True
    with pytest.raises(ValueError, match="discounted"):
        quote_delivery(plan, context)

    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("Independent checking cannot call quotation.")

    monkeypatch.setattr("roomcraft_solver.costing.quote_delivery", forbidden)
    total, issues = check_budget_inputs(plan, context)
    assert total is None and any(i.code == "DELIVERY_MISMATCH" for i in issues)


@pytest.mark.parametrize("value", [None, 9999])
def test_unknown_or_understated_regular_price_remains_invalid(
    order_case: tuple[Plan, VerificationContext],
    value: int | None,
) -> None:
    plan, context = order_case
    _regular(context)
    context.delivery.product_terms["test_product"].reference_price_cents = value
    with pytest.raises(ValueError):
        quote_delivery(plan, context)
    assert check_budget_inputs(plan, context)[0] is None


@pytest.mark.parametrize("value", [1, 0, "true", "false", None])
def test_regular_price_condition_is_a_strict_boolean(value: object) -> None:
    with pytest.raises(ValidationError):
        DeliveryRule(
            id="regular",
            retailer_id="shop",
            postal_codes=["80331"],
            mode="per_order",
            fee_cents=8900,
            subtotal_basis="reference",
            regular_price_only=value,
        )


def test_regular_only_requires_reference_basis() -> None:
    with pytest.raises(ValidationError, match="reference prices"):
        DeliveryRule(
            id="regular",
            retailer_id="shop",
            postal_codes=["80331"],
            mode="per_order",
            fee_cents=8900,
            regular_price_only=True,
        )


@pytest.mark.parametrize(
    "goods,fee",
    [
        (39999, 8900),
        (40000, 8900),
        (40001, 9900),
        (99999, 9900),
        (100000, 9900),
        (100001, 15900),
    ],
)
def test_integer_cent_room_delivery_boundaries_are_independently_reconstructed(
    order_case: tuple[Plan, VerificationContext],
    goods: int,
    fee: int,
) -> None:
    plan, context = order_case
    # One authored purchase lets the odd-cent boundaries be tested exactly.
    plan.items = plan.items[:1]
    snapshot = context.products["test_product"]
    snapshot.price_cents = goods
    plan.items[0].snapshot = snapshot.model_copy(deep=True)
    context.budget_cents = plan.budget_cents = 200000
    rule = _regular(context)
    rule.fee_cents = None
    rule.subtotal_bands = [
        DeliveryBand(min_subtotal_cents=0, max_subtotal_cents=40001, fee_cents=8900),
        DeliveryBand(min_subtotal_cents=40001, max_subtotal_cents=100001, fee_cents=9900),
        DeliveryBand(min_subtotal_cents=100001, fee_cents=15900),
    ]
    plan.delivery = quote_delivery(plan, context)
    assert plan.delivery.orders[0].fee_cents == fee
    assert check_budget_inputs(plan, context) == (goods + fee, [])
    plan.delivery.orders[0].fee_cents = fee - 1
    assert any(i.code == "DELIVERY_MISMATCH" for i in check_budget_inputs(plan, context)[1])
