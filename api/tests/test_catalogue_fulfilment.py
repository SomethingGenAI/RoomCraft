"""Labelled synthetic evidence, never a reviewed retailer fulfilment policy."""

from datetime import timedelta

import pytest
from catalogue_fixtures import NOW, OBSERVED, approve_record, source_length

from roomcraft_api.catalogue import catalogue_snapshot_id, review_hash, validate_catalogue
from roomcraft_schema.catalogue import (
    CatalogueFile,
    FulfilmentEvidence,
    PackageEvidence,
    PriceEvidence,
    SourceMass,
)
from roomcraft_schema.commerce import DeliveryLimits


@pytest.fixture
def shipping_catalogue(catalogue: CatalogueFile) -> CatalogueFile:
    product = catalogue.products[0]
    evidence = product.identity_evidence.model_copy(deep=True)
    package_dimensions = product.dimensions.model_copy(deep=True)
    package_dimensions.kind = "packaging"
    package_dimensions.width = source_length("500.1", "mm")
    package_dimensions.depth = source_length("0.4", "m")
    package_dimensions.height = source_length("5")
    product.fulfilment = FulfilmentEvidence(
        reference_price=PriceEvidence(amount="59.99", currency="EUR", evidence=evidence),
        surcharge=PriceEvidence(
            amount="1.50", currency="EUR", evidence=evidence.model_copy(deep=True)
        ),
        packages=[
            PackageEvidence(
                dimensions=package_dimensions,
                weight=SourceMass(value="5.0001", unit="kg"),
                quantity=2,
                evidence=evidence.model_copy(deep=True),
            )
        ],
        packages_complete=True,
    )
    rule = catalogue.delivery_rules[0].rule
    rule.subtotal_basis = "reference"
    rule.product_surcharges = True
    rule.limits = DeliveryLimits(max_order_weight_g=100000)
    approve_record(product)
    approve_record(catalogue.delivery_rules[0])
    return catalogue


@pytest.mark.parametrize("surcharge", ["0", "1.50"])
def test_conditionally_required_delivery_evidence_normalizes_exactly(
    shipping_catalogue: CatalogueFile,
    surcharge: str,
) -> None:
    shipping_catalogue.products[0].fulfilment.surcharge.amount = surcharge
    approve_record(shipping_catalogue.products[0])
    checked = validate_catalogue(shipping_catalogue, postal_code="80331", as_of=NOW)
    assert checked.assessments[0].eligible, checked.assessments[0].issues
    terms = checked.delivery.product_terms["test_product"]
    assert terms.reference_price_cents == 5999
    assert terms.surcharge_cents == (0 if surcharge == "0" else 150)
    package = terms.packages[0]
    assert (package.w_cm, package.d_cm, package.h_cm, package.weight_g, package.quantity) == (
        51,
        40,
        5,
        5001,
        2,
    )


@pytest.mark.parametrize("missing", ["all", "reference", "surcharge", "packages", "complete"])
def test_missing_fulfilment_evidence_is_not_zero(
    shipping_catalogue: CatalogueFile, missing: str
) -> None:
    product = shipping_catalogue.products[0]
    if missing == "all":
        product.fulfilment = None
    elif missing == "reference":
        product.fulfilment.reference_price = None
    elif missing == "surcharge":
        product.fulfilment.surcharge = None
    elif missing == "packages":
        product.fulfilment.packages = []
    else:
        product.fulfilment.packages_complete = False
    approve_record(product)
    checked = validate_catalogue(shipping_catalogue, postal_code="80331", as_of=NOW)
    assert not checked.assessments[0].eligible and checked.assessments[0].snapshot is None
    assert not checked.delivery.product_terms and not checked.delivery.product_rule_ids


@pytest.mark.parametrize(
    "bad",
    [
        "assembled",
        "zero_weight",
        "currency",
        "fractional_cent",
        "low_reference",
        "expired",
        "future",
        "stale",
    ],
)
def test_invalid_fulfilment_evidence_blocks_even_with_matching_approval(
    shipping_catalogue: CatalogueFile, bad: str
) -> None:
    product = shipping_catalogue.products[0]
    terms = product.fulfilment
    if bad == "assembled":
        terms.packages[0].dimensions.kind = "assembled"
    elif bad == "zero_weight":
        terms.packages[0].weight.value = "0"
    elif bad == "currency":
        terms.surcharge.currency = "USD"
    elif bad == "fractional_cent":
        terms.surcharge.amount = "0.001"
    elif bad == "low_reference":
        terms.reference_price.amount = "40"
    elif bad == "expired":
        terms.reference_price.valid_until = NOW
    elif bad == "future":
        terms.surcharge.valid_from = NOW + timedelta(seconds=1)
    else:
        terms.reference_price.evidence.observed_at = OBSERVED - timedelta(days=2)
    approve_record(product)
    result = validate_catalogue(shipping_catalogue, postal_code="80331", as_of=NOW).assessments[0]
    assert not result.eligible and result.snapshot is None
    assert any(i.field.startswith("fulfilment") for i in result.issues)


def test_package_and_tariff_edits_change_approval_and_snapshot_identity(
    shipping_catalogue: CatalogueFile,
) -> None:
    product, tariff = shipping_catalogue.products[0], shipping_catalogue.delivery_rules[0]
    snapshot = catalogue_snapshot_id(shipping_catalogue)
    product.fulfilment.packages[0].quantity += 1
    assert review_hash(product) != product.approval.content_hash
    assert catalogue_snapshot_id(shipping_catalogue) != snapshot
    tariff.rule.limits.max_order_weight_g += 1
    assert review_hash(tariff) != tariff.approval.content_hash
    result = validate_catalogue(shipping_catalogue, postal_code="80331", as_of=NOW).assessments[0]
    assert not result.eligible
