"""Synthetic country tariffs retain product evidence and legacy content identities."""

import pytest
from catalogue_fixtures import NOW, approve_record
from test_catalogue_assembly import make_assembly
from test_self_transport import _scenario

from roomcraft_api.catalogue import catalogue_snapshot_id, review_hash, validate_catalogue
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_solver.costing import quote_delivery


def _country(catalogue: CatalogueFile) -> None:
    tariff = catalogue.delivery_rules[0]
    tariff.rule.country_scope = "DE"
    tariff.rule.postal_codes = []
    tariff.rule.postal_code_surcharges = {"12345": 777}
    approve_record(tariff)


@pytest.mark.parametrize("postcode", ["80331", "10115", "20095", "12345"])
def test_country_tariff_accepts_other_destinations_with_separate_stock_evidence(
    catalogue: CatalogueFile, postcode: str
) -> None:
    _country(catalogue)
    product = catalogue.products[0]
    product.availability.postal_codes = [postcode]
    approve_record(product)
    checked = validate_catalogue(catalogue, postal_code=postcode, as_of=NOW)
    assert checked.assessments[0].eligible, checked.assessments[0].issues
    assert checked.delivery.rules["tariff"].country_scope == "DE"
    assert checked.delivery.rules["tariff"].postal_code_surcharges == {"12345": 777}


def test_country_tariff_never_expands_unconfirmed_product_availability(
    catalogue: CatalogueFile,
) -> None:
    _country(catalogue)
    checked = validate_catalogue(catalogue, postal_code="10115", as_of=NOW)
    issues = checked.assessments[0].issues
    assert not checked.assessments[0].eligible
    assert any(i.field == "availability" and i.code == "DESTINATION" for i in issues)
    assert not any(i.field == "delivery" and i.code == "DESTINATION" for i in issues)


def test_legacy_listed_tariff_keeps_destination_gate(catalogue: CatalogueFile) -> None:
    product = catalogue.products[0]
    product.availability.postal_codes = ["10115"]
    approve_record(product)
    checked = validate_catalogue(catalogue, postal_code="10115", as_of=NOW)
    assert any(
        i.field == "delivery" and i.code == "DESTINATION" for i in checked.assessments[0].issues
    )


def test_scope_or_surcharge_edit_requires_new_source_review(catalogue: CatalogueFile) -> None:
    tariff = catalogue.delivery_rules[0]
    approved = tariff.approval.content_hash
    tariff.rule.country_scope = "DE"
    tariff.rule.postal_codes = []
    assert review_hash(tariff) != approved
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert not checked.assessments[0].eligible
    approve_record(tariff)
    approved = tariff.approval.content_hash
    tariff.rule.postal_code_surcharges = {"80331": 777}
    assert review_hash(tariff) != approved
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert not checked.assessments[0].eligible
    approve_record(tariff)
    assert validate_catalogue(catalogue, postal_code="80331", as_of=NOW).assessments[0].eligible


def test_explicit_empty_defaults_preserve_review_and_snapshot_hashes(
    catalogue: CatalogueFile,
) -> None:
    original = catalogue_snapshot_id(catalogue)
    original_review = review_hash(catalogue.delivery_rules[0])
    payload = catalogue.model_dump(mode="json")
    payload["delivery_rules"][0]["rule"].update(country_scope=None, postal_code_surcharges={})
    restored = CatalogueFile.model_validate(payload)
    assert catalogue_snapshot_id(restored) == original
    assert review_hash(restored.delivery_rules[0]) == original_review
    assert restored.delivery_rules[0].approval.content_hash == original_review
    assert validate_catalogue(restored, postal_code="80331", as_of=NOW).assessments[0].eligible


def test_self_transport_ignores_country_tariff_for_complete_assembly(
    catalogue: CatalogueFile,
) -> None:
    make_assembly(catalogue)
    _country(catalogue)
    room, plan, context, _ = _scenario(catalogue, budget=8999)
    quoted = quote_delivery(plan, context)
    assert quoted.fulfilment_mode == "self_transport"
    assert quoted.orders == []
    assert quoted.product_subtotal_cents == 8999
