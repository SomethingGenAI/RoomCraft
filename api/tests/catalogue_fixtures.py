"""Explicitly synthetic records and approvals: no retailer or human-review evidence."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from roomcraft_api.catalogue import review_hash
from roomcraft_schema.catalogue import (
    Approval,
    AvailabilityEvidence,
    CatalogueDelivery,
    CatalogueFile,
    CataloguePolicy,
    CatalogueProduct,
    ClearanceEvidence,
    ClearanceHeuristic,
    DimensionsEvidence,
    Evidence,
    PriceEvidence,
    SourceLength,
)
from roomcraft_schema.commerce import DeliveryRule

OBSERVED = datetime(2026, 11, 28, 10, tzinfo=UTC)
REVIEWED = OBSERVED + timedelta(minutes=1)
NOW = OBSERVED + timedelta(minutes=30)


def approve_record(record: CataloguePolicy | CatalogueProduct | CatalogueDelivery) -> None:
    record.approval = Approval(
        content_hash=review_hash(record),
        reviewed_by="synthetic_test",
        reviewed_at=REVIEWED,
        rationale="Synthetic test approval; not an actual human review.",
    )


def source_length(value: str, unit: str = "cm") -> SourceLength:
    return SourceLength(value=value, unit=unit)


def make_catalogue() -> CatalogueFile:
    evidence = Evidence(
        url="https://example.test/product/exact-variant",
        observed_at=OBSERVED,
        locator="synthetic fixture",
        excerpt="Artificial dimensions and prices for testing only.",
    )
    policy = CataloguePolicy(
        id="test_policy",
        max_price_age_hours=24,
        max_availability_age_hours=2,
        max_delivery_age_hours=24,
        style_tags=["modern"],
        heuristics={
            "equal": ClearanceHeuristic(
                id="equal",
                method="equal_leaves",
                categories=["storage"],
                rationale="Test equal-leaf formula",
                validation_evidence=["https://example.test/test"],
            ),
            "depth": ClearanceHeuristic(
                id="depth",
                method="depth_ratio",
                categories=["storage"],
                numerator=3,
                denominator=2,
                rationale="Synthetic ratio, not a production assumption",
                validation_evidence=["https://example.test/test"],
            ),
        },
    )
    tariff = CatalogueDelivery(
        id="tariff",
        rule=DeliveryRule(
            id="tariff",
            retailer_id="shop",
            postal_codes=["80331"],
            mode="per_order",
            fee_cents=1000,
        ),
        evidence=evidence.model_copy(deep=True),
    )
    product = CatalogueProduct(
        id="test_product",
        retailer_id="shop",
        variant_id="exact-variant",
        product_url="https://example.test/product/exact-variant",
        title="Synthetic cabinet",
        category="storage",
        style_tags=["modern"],
        image_url="https://example.test/image.jpg",
        identity_evidence=evidence.model_copy(deep=True),
        dimensions=DimensionsEvidence(
            width=source_length("500.1", "mm"),
            depth=source_length("0.4", "m"),
            height=source_length("75.2"),
            kind="assembled",
            evidence=evidence.model_copy(deep=True),
        ),
        price=PriceEvidence(
            amount="49.99", currency="EUR", evidence=evidence.model_copy(deep=True)
        ),
        availability=AvailabilityEvidence(
            state="available", postal_codes=["80331"], evidence=evidence.model_copy(deep=True)
        ),
        clearance=ClearanceEvidence(
            method="measured",
            extent=source_length("50.1", "mm"),
            other_sides_cm={"left": 0, "back": 0, "right": 0},
            evidence=evidence.model_copy(deep=True),
        ),
        access_sides=["front"],
        access_evidence=evidence.model_copy(deep=True),
        complete_for_use=True,
        installation="freestanding",
        use_evidence=[evidence.model_copy(deep=True)],
        delivery_rule_id="tariff",
    )
    for record in (policy, tariff, product):
        approve_record(record)
    return CatalogueFile(
        schema_version="1.0", policy=policy, products=[product], delivery_rules=[tariff]
    )


def repo_catalogue() -> tuple[CatalogueFile, None]:
    """The checked-in catalogue file, standing in for the database catalogue in tests."""
    from roomcraft_api.config import REPO_ROOT, Settings

    path = REPO_ROOT / Settings(_env_file=None).catalogue_path
    return CatalogueFile.model_validate_json(path.read_bytes()), None


# Production passes the database catalogue's categories; there is no file fallback (ROO-134).
REPO_CATEGORIES = frozenset(product.category for product in repo_catalogue()[0].products)
