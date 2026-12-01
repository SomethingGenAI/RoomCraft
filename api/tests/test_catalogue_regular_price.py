"""Source eligibility for ordinary full-price delivery, using authored facts."""

from catalogue_fixtures import NOW, approve_record

from roomcraft_api.catalogue import catalogue_snapshot_id, validate_catalogue
from roomcraft_schema.catalogue import CatalogueFile, FulfilmentEvidence


def test_regular_tariff_requires_equal_sourced_price(catalogue: CatalogueFile) -> None:
    product = catalogue.products[0]
    tariff = catalogue.delivery_rules[0]
    tariff.rule.subtotal_basis = "reference"
    tariff.rule.regular_price_only = True
    product.fulfilment = FulfilmentEvidence(reference_price=product.price.model_copy(deep=True))
    for record in (product, tariff):
        approve_record(record)
    checked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert checked.assessments[0].eligible, checked.assessments[0].issues
    product.fulfilment.reference_price.amount = "50.00"
    approve_record(product)
    blocked = validate_catalogue(catalogue, postal_code="80331", as_of=NOW)
    assert not blocked.assessments[0].eligible
    assert any(
        i.field == "fulfilment.reference_price" and i.code == "UNSUPPORTED"
        for i in blocked.assessments[0].issues
    )


def test_absent_regular_condition_preserves_legacy_snapshot(catalogue: CatalogueFile) -> None:
    original = catalogue_snapshot_id(catalogue)
    value = catalogue.model_dump(mode="json")
    value["delivery_rules"][0]["rule"]["regular_price_only"] = False
    restored = CatalogueFile.model_validate(value)
    assert catalogue_snapshot_id(restored) == original
