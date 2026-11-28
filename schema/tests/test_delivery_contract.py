"""Reject ambiguous tariffs before either independent arithmetic path consumes them."""

import pytest
from pydantic import ValidationError

from roomcraft_schema.commerce import DeliveryRule

BASE = dict(id="tariff", retailer_id="shop", postal_codes=["80331"], mode="per_order")


@pytest.mark.parametrize(
    "terms",
    [
        {},
        {"fee_cents": 0, "subtotal_bands": [{"min_subtotal_cents": 0, "fee_cents": 100}]},
        {
            "subtotal_bands": [
                {"min_subtotal_cents": 100, "max_subtotal_cents": 100, "fee_cents": 1}
            ]
        },
        {
            "subtotal_bands": [
                {"min_subtotal_cents": 0, "max_subtotal_cents": 101, "fee_cents": 1},
                {"min_subtotal_cents": 100, "fee_cents": 2},
            ]
        },
        {
            "subtotal_bands": [
                {"min_subtotal_cents": 0, "fee_cents": 1},
                {"min_subtotal_cents": 100, "fee_cents": 2},
            ]
        },
        {"subtotal_bands": [{"min_subtotal_cents": 0, "fee_cents": 1}], "mode": "per_item"},
        {
            "subtotal_bands": [{"min_subtotal_cents": 0, "fee_cents": 1}],
            "free_at_subtotal_cents": 100,
        },
        {"fee_cents": 0, "limits": {}},
        {"fee_cents": 0, "limits": {"max_order_weight_g": 0}},
        {"fee_cents": 0, "limits": {"max_package_dimensions_cm": [10, 20]}},
        {"fee_cents": 0, "limits": {"max_package_weight_g": True}},
    ],
)
def test_ambiguous_and_invalid_delivery_terms_are_rejected(terms: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        DeliveryRule.model_validate({**BASE, **terms})


def test_price_band_gap_is_explicit_unknown_coverage_not_an_implied_zero_fee() -> None:
    rule = DeliveryRule.model_validate(
        {
            **BASE,
            "subtotal_bands": [
                {"min_subtotal_cents": 0, "max_subtotal_cents": 1000, "fee_cents": 100},
                {"min_subtotal_cents": 1001, "fee_cents": 200},
            ],
        }
    )
    assert rule.fee_cents is None and rule.subtotal_bands[0].max_subtotal_cents == 1000
