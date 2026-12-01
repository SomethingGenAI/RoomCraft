"""Synthetic destination scope and surcharge contract; no retailer rate assumptions."""

import pytest
from pydantic import ValidationError

from roomcraft_schema.commerce import DeliveryRule

BASE = dict(id="tariff", retailer_id="shop", mode="per_order", fee_cents=1000)


@pytest.mark.parametrize(
    "change",
    [
        {},
        {"country_scope": "AT"},
        {"country_scope": "DE", "country": "FR"},
        {"country_scope": "DE", "postal_codes": ["80331"]},
        {"postal_codes": ["80331", "80331"]},
        {"postal_codes": ["80331"], "postal_code_surcharges": {"10115": 100}},
        {"country_scope": "DE", "postal_code_surcharges": {"1234": 100}},
        {"country_scope": "DE", "postal_code_surcharges": {"123456": 100}},
        {"country_scope": "DE", "postal_code_surcharges": {12345: 100}},
    ],
)
def test_rejects_missing_ambiguous_duplicate_and_invalid_scopes(change: dict) -> None:
    with pytest.raises(ValidationError):
        DeliveryRule.model_validate({**BASE, **change})


@pytest.mark.parametrize("amount", [-1, 0.5, "100", True])
def test_destination_surcharge_is_exact_nonnegative_cents(amount: object) -> None:
    with pytest.raises(ValidationError):
        DeliveryRule.model_validate(
            {**BASE, "country_scope": "DE", "postal_code_surcharges": {"12345": amount}}
        )


def test_complete_exact_quote_cannot_add_an_unquoted_destination_charge() -> None:
    with pytest.raises(ValidationError, match="complete flat"):
        DeliveryRule.model_validate(
            {
                **BASE,
                "postal_codes": ["80331"],
                "postal_code_surcharges": {"80331": 100},
                "exact_basket": [{"product_id": "sku", "quantity": 1, "unit_price_cents": 500}],
            }
        )


def test_default_fields_preserve_the_complete_old_serialized_shape() -> None:
    expected = {
        **BASE,
        "country": "DE",
        "postal_codes": ["80331"],
        "free_at_subtotal_cents": None,
        "subtotal_bands": [],
        "subtotal_basis": "purchase",
        "product_surcharges": False,
        "limits": None,
        "exact_basket": None,
    }
    rule = DeliveryRule.model_validate(expected)
    assert rule.model_dump() == expected
    explicit = DeliveryRule.model_validate(
        {**expected, "country_scope": None, "postal_code_surcharges": {}}
    )
    assert explicit.model_dump() == expected
    assert explicit.model_dump_json() == rule.model_dump_json()


def test_country_scope_and_explicit_zero_surcharge_are_retained() -> None:
    rule = DeliveryRule.model_validate(
        {**BASE, "country_scope": "DE", "postal_code_surcharges": {"12345": 0}}
    )
    assert rule.postal_codes == []
    assert rule.model_dump()["country_scope"] == "DE"
    assert rule.model_dump()["postal_code_surcharges"] == {"12345": 0}
    assert DeliveryRule.model_validate_json(rule.model_dump_json()) == rule
