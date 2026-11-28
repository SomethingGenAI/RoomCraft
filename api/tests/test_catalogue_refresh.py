"""Authored retailer fixtures exercise refresh; they are not product/reviewer evidence."""

import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from catalogue_fixtures import NOW, OBSERVED, approve_record
from pydantic import HttpUrl

from roomcraft_api.catalogue import catalogue_snapshot_id, validate_catalogue
from roomcraft_api.catalogue_refresh import main, refresh_catalogue_product, refresh_ikea_product
from roomcraft_api.catalogue_store import CatalogueStoreError, read_catalogue_file
from roomcraft_schema.catalogue import CatalogueFile

URL = "https://www.ikea.com/de/de/p/synthetic-shelf-12345678/"
REFRESHED_AT = NOW + timedelta(minutes=30)


@pytest.fixture
def ikea_catalogue(catalogue: CatalogueFile) -> CatalogueFile:
    product = catalogue.products[0]
    product.retailer_id = "ikea_de"
    product.variant_id = "12345678"
    product.product_url = HttpUrl(URL)
    product.image_sha256 = "sha256:" + "a" * 64
    catalogue.delivery_rules[0].rule.retailer_id = "ikea_de"
    approve_record(product)
    approve_record(catalogue.delivery_rules[0])
    return catalogue


@pytest.fixture
def source() -> dict[str, object]:
    return {
        "@type": "Product",
        "mpn": "123.456.78",
        "name": "Synthetic shelf",
        "width": "80 cm",
        "depth": "28 cm",
        "height": "202 cm",
        "image": "https://example.test/image.jpg",
        "offers": {
            "@type": "Offer",
            "url": URL,
            "price": "59.99",
            "priceCurrency": "EUR",
            "availability": "https://schema.org/InStock",
        },
    }


def _html(source: dict[str, object]) -> str:
    return '<script type="application/ld+json">' + json.dumps(source) + "</script>"


def test_refresh_preserves_history_but_invalidates_approval_and_vectors(
    ikea_catalogue: CatalogueFile, source: dict[str, object]
) -> None:
    before = ikea_catalogue.model_dump_json()
    original = ikea_catalogue.products[0]
    assert (
        validate_catalogue(ikea_catalogue, postal_code="80331", as_of=NOW).assessments[0].eligible
    )
    refreshed = refresh_catalogue_product(
        ikea_catalogue, original.id, _html(source), observed_at=REFRESHED_AT
    )
    product = refreshed.products[0]
    assert catalogue_snapshot_id(refreshed) != catalogue_snapshot_id(ikea_catalogue)
    assert product.price.amount == "59.99" and product.price.evidence.observed_at == REFRESHED_AT
    assert product.dimensions.width.value == "80"
    assert product.approval is None and product.image_sha256 is None
    assert product.image_url == original.image_url  # Same URL does not prove identical bytes.
    assert (
        product.clearance == original.clearance
        and product.access_evidence == original.access_evidence
    )
    assert product.style_tags == original.style_tags and product.complete_for_use is True
    assert refreshed.delivery_rules == ikea_catalogue.delivery_rules
    assert refreshed.policy == ikea_catalogue.policy and ikea_catalogue.model_dump_json() == before
    assessment = validate_catalogue(refreshed, postal_code="80331", as_of=REFRESHED_AT)
    assert not assessment.assessments[0].eligible and assessment.assessments[0].snapshot is None


@pytest.mark.parametrize("missing", ["offers", "width", "image"])
def test_missing_source_fields_do_not_inherit_previous_facts(
    ikea_catalogue: CatalogueFile, source: dict[str, object], missing: str
) -> None:
    del source[missing]
    product = refresh_ikea_product(
        ikea_catalogue.products[0], _html(source), observed_at=REFRESHED_AT
    )
    if missing == "offers":
        assert product.price is None and product.availability is None
    elif missing == "width":
        assert product.dimensions is None
    else:
        assert product.image_url is None and product.image_sha256 is None
    assert product.approval is None


@pytest.mark.parametrize("stock", ["InStock", "OutOfStock", "Discontinued"])
def test_refresh_does_not_invent_destination_availability(
    ikea_catalogue: CatalogueFile, source: dict[str, object], stock: str
) -> None:
    source["offers"]["availability"] = "https://schema.org/" + stock
    product = refresh_ikea_product(
        ikea_catalogue.products[0], _html(source), observed_at=REFRESHED_AT
    )
    assert product.availability.state == ("unknown" if stock == "InStock" else "unavailable")
    assert product.availability.postal_codes == []


@pytest.mark.parametrize("failure", ["malformed", "wrong_variant", "old", "future", "naive"])
def test_failed_refresh_leaves_old_evidence_untouched(
    ikea_catalogue: CatalogueFile, source: dict[str, object], failure: str
) -> None:
    before = ikea_catalogue.model_dump_json()
    stamp = REFRESHED_AT
    if failure == "wrong_variant":
        source["mpn"] = "123.456.79"
    elif failure == "old":
        stamp = OBSERVED - timedelta(seconds=1)
    elif failure == "future":
        stamp = datetime.now(UTC) + timedelta(days=1)
    elif failure == "naive":
        stamp = REFRESHED_AT.replace(tzinfo=None)
    page = "no product here" if failure == "malformed" else _html(source)
    with pytest.raises(ValueError):
        refresh_catalogue_product(ikea_catalogue, "test_product", page, observed_at=stamp)
    assert ikea_catalogue.model_dump_json() == before


def test_cli_writes_a_separate_candidate_and_refuses_overwrite(
    ikea_catalogue: CatalogueFile,
    source: dict[str, object],
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original, page, output = [tmp_path / name for name in ("input.json", "page.html", "new.json")]
    original.write_text(ikea_catalogue.model_dump_json())
    page.write_text(_html(source))
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "refresh",
            str(original),
            "test_product",
            str(page),
            "--observed-at",
            REFRESHED_AT.isoformat(),
            "--output",
            str(output),
        ],
    )
    assert main() == 0
    first = output.read_bytes()
    assert read_catalogue_file(output).products[0].approval is None
    assert main() == 1 and output.read_bytes() == first
    assert read_catalogue_file(original) == ikea_catalogue


def test_catalogue_file_has_a_bounded_read(tmp_path: Path) -> None:
    path = tmp_path / "oversized.json"
    path.write_bytes(b" " * 8_000_001)
    with pytest.raises(CatalogueStoreError, match="TOO_LARGE"):
        read_catalogue_file(path)
