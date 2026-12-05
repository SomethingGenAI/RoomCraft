"""Authored retailer fixtures exercise refresh; they are not product/reviewer evidence."""

import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import BinaryIO, TextIO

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


def test_refresh_clears_reviewed_bed_profile_capabilities(
    ikea_catalogue: CatalogueFile, source: dict[str, object]
) -> None:
    original = ikea_catalogue.products[0]
    original.category = "bed"
    original.allowed_bed_access_profiles = ["single_left", "single_right"]
    approve_record(original)
    refreshed = refresh_catalogue_product(
        ikea_catalogue, original.id, _html(source), observed_at=REFRESHED_AT
    )
    assert refreshed.products[0].allowed_bed_access_profiles == []
    assert refreshed.products[0].approval is None
    assert original.allowed_bed_access_profiles == ["single_left", "single_right"]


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
    assert product.style_tags == original.style_tags
    assert product.complete_for_use is None and product.installation is None
    assert product.use_evidence == []  # Missing new notes must not inherit old evidence.
    assert refreshed.delivery_rules == ikea_catalogue.delivery_rules
    assert refreshed.policy == ikea_catalogue.policy and ikea_catalogue.model_dump_json() == before
    assessment = validate_catalogue(refreshed, postal_code="80331", as_of=REFRESHED_AT)
    assert not assessment.assessments[0].eligible and assessment.assessments[0].snapshot is None


@pytest.mark.parametrize("installed_height", ["100.7 cm", "unknown", ""])
def test_refresh_uses_installed_height_or_rejects_without_changing_history(
    ikea_catalogue: CatalogueFile, source: dict[str, object], installed_height: str
) -> None:
    source["height"] = "100 cm"
    original = ikea_catalogue.products[0]
    before = original.model_dump_json()
    page = _html(source) + (
        '<ul class="pipf-measurements-tab__measurement-list"><li>'
        '<span class="pipf-measurements-tab__measurement-name">Höhe mit Füßen</span>'
        f'<span class="pipf-measurements-tab__measurement-value">{installed_height}</span>'
        "</li></ul>"
    )
    if installed_height != "100.7 cm":
        with pytest.raises(ValueError, match="overall height"):
            refresh_ikea_product(original, page, observed_at=REFRESHED_AT)
    else:
        refreshed = refresh_ikea_product(original, page, observed_at=REFRESHED_AT)
        assert refreshed.dimensions.height.value == "100.7"
        assert refreshed.approval is refreshed.installation is refreshed.complete_for_use is None
    assert original.model_dump_json() == before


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
    source["name"] = "Synthetic shelf, weiß"
    original.write_text(ikea_catalogue.model_dump_json(), encoding="utf-8")
    page.write_text(_html(source), encoding="utf-8")
    path_open = Path.open

    def windows_open(path: Path, mode: str = "r", **kwargs: object) -> BinaryIO | TextIO:
        if "b" not in mode:
            kwargs.setdefault("encoding", "cp1252")
        return path_open(path, mode, **kwargs)

    # Emulate a non-UTF-8 default even on Linux/macOS; the writer must choose UTF-8.
    monkeypatch.setattr(Path, "open", windows_open)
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
    assert "weiß" in first.decode("utf-8")
    assert read_catalogue_file(output).products[0].approval is None
    assert main() == 1 and output.read_bytes() == first
    assert read_catalogue_file(original) == ikea_catalogue


def test_catalogue_file_has_a_bounded_read(tmp_path: Path) -> None:
    path = tmp_path / "oversized.json"
    path.write_bytes(b" " * 8_000_001)
    with pytest.raises(CatalogueStoreError, match="TOO_LARGE"):
        read_catalogue_file(path)


def test_jysk_refresh_retains_variant_identity_and_invalidates_use_conclusions(
    catalogue: CatalogueFile,
) -> None:
    product = catalogue.products[0]
    product.retailer_id = "jysk_de"
    product.variant_id = "1234567"
    product.product_url = HttpUrl("https://jysk.de/buro/schreibtische/synthetic-desk")
    product.image_sha256 = "sha256:" + "c" * 64
    approve_record(product)
    before = catalogue.model_dump_json()
    page = (
        _html(
            {
                "@type": "ProductGroup",
                "hasVariant": [
                    {
                        "@type": "Product",
                        "sku": "1234567",
                        "name": "Synthetic JYSK desk",
                        "image": "https://example.test/new.jpg",
                        "offers": {
                            "@type": "Offer",
                            "url": str(product.product_url),
                            "price": "80",
                            "priceCurrency": "EUR",
                            "availability": "https://schema.org/InStock",
                        },
                    }
                ],
            }
        )
        + """<table>
        <tr><th>Größe montiert</th><td>Breite: 60 cm, Länge: 120 cm, Höhe: 75 cm</td></tr>
        <tr><th>Montagestatus</th><td>Selbstmontage</td></tr>
        <tr><th>Sicherheit</th><td>Must anchor to wall</td></tr>
        </table>"""
    )
    fresh = refresh_catalogue_product(catalogue, product.id, page, observed_at=REFRESHED_AT)
    updated = fresh.products[0]
    assert updated.id == product.id and updated.variant_id == "1234567"
    assert updated.price.amount == "80" and updated.dimensions.height.value == "75"
    assert updated.approval is updated.installation is updated.complete_for_use is None
    assert updated.image_sha256 is None
    assert updated.availability.postal_codes == []
    assert "Must anchor" in " ".join(e.excerpt for e in updated.use_evidence)
    assert catalogue.model_dump_json() == before
    assert fresh.policy == catalogue.policy and fresh.delivery_rules == catalogue.delivery_rules
    with pytest.raises(ValueError):
        refresh_catalogue_product(
            catalogue, product.id, page.replace('"1234567"', '"7654321"'), observed_at=REFRESHED_AT
        )
    assert catalogue.model_dump_json() == before


def test_refresh_cannot_replace_newer_installation_evidence(
    ikea_catalogue: CatalogueFile, source: dict[str, object]
) -> None:
    ikea_catalogue.products[0].use_evidence[0].observed_at = REFRESHED_AT + timedelta(seconds=1)
    before = ikea_catalogue.model_dump_json()
    with pytest.raises(ValueError, match="newer"):
        refresh_catalogue_product(
            ikea_catalogue, "test_product", _html(source), observed_at=REFRESHED_AT
        )
    assert ikea_catalogue.model_dump_json() == before


def test_refresh_clears_package_and_reference_price_conclusions(
    ikea_catalogue: CatalogueFile, source: dict[str, object]
) -> None:
    from roomcraft_schema.catalogue import FulfilmentEvidence

    product = ikea_catalogue.products[0]
    product.fulfilment = FulfilmentEvidence(reference_price=product.price.model_copy(deep=True))
    original = product.model_dump()
    refreshed = refresh_ikea_product(product, _html(source), observed_at=REFRESHED_AT)
    assert refreshed.fulfilment is None and refreshed.approval is None
    assert product.model_dump() == original


def test_older_refresh_cannot_replace_newer_fulfilment_evidence(
    ikea_catalogue: CatalogueFile, source: dict[str, object]
) -> None:
    from roomcraft_schema.catalogue import FulfilmentEvidence

    product = ikea_catalogue.products[0]
    reference = product.price.model_copy(deep=True)
    reference.evidence.observed_at = REFRESHED_AT + timedelta(seconds=1)
    product.fulfilment = FulfilmentEvidence(reference_price=reference)
    before = product.model_dump()
    with pytest.raises(ValueError, match="newer"):
        refresh_ikea_product(product, _html(source), observed_at=REFRESHED_AT)
    assert product.model_dump() == before


def test_refresh_replaces_all_packages_and_does_not_retain_old_shipping_price_terms(
    ikea_catalogue: CatalogueFile, source: dict[str, object]
) -> None:
    from test_catalogue_packaging import _card, _group, _section

    from roomcraft_schema.catalogue import FulfilmentEvidence

    original = ikea_catalogue.products[0]
    original.fulfilment = FulfilmentEvidence(reference_price=original.price.model_copy(deep=True))
    before = original.model_dump()
    page = _html(source) + _section(_group(cards=_card(number=1) + _card(number=2)), total=2)
    fresh = refresh_ikea_product(original, page, observed_at=REFRESHED_AT)
    assert fresh.fulfilment.packages_complete and len(fresh.fulfilment.packages) == 2
    assert all(p.evidence.observed_at == REFRESHED_AT for p in fresh.fulfilment.packages)
    assert fresh.fulfilment.reference_price is fresh.fulfilment.surcharge is fresh.approval is None
    assert original.model_dump() == before
    with pytest.raises(ValueError, match="declared total"):
        refresh_ikea_product(
            original, page.replace("aus 2 Paketen", "aus 3 Paketen"), observed_at=REFRESHED_AT
        )
    assert original.model_dump() == before


def test_refresh_resets_anchor_requirements_and_preserves_history(
    ikea_catalogue: CatalogueFile, source: dict[str, object]
) -> None:
    from test_catalogue import _anchor_evidence

    product = ikea_catalogue.products[0]
    product.installation = "wall_anchored"
    product.wall_anchoring = _anchor_evidence(ikea_catalogue)
    before = product.model_dump()
    fresh = refresh_ikea_product(product, _html(source), observed_at=REFRESHED_AT)
    assert fresh.wall_anchoring is fresh.installation is fresh.approval is None
    assert product.model_dump() == before
    product.wall_anchoring.evidence.observed_at = REFRESHED_AT + timedelta(seconds=1)
    with pytest.raises(ValueError, match="newer"):
        refresh_ikea_product(product, _html(source), observed_at=REFRESHED_AT)


def test_base_refresh_cannot_reaffirm_unobserved_assembly_components(
    ikea_catalogue: CatalogueFile,
    source: dict[str, object],
) -> None:
    from test_catalogue_assembly import make_assembly

    make_assembly(ikea_catalogue)
    product = ikea_catalogue.products[0]
    before = product.model_dump()
    fresh = refresh_ikea_product(product, _html(source), observed_at=REFRESHED_AT)
    assert fresh.assembly is fresh.complete_for_use is fresh.approval is None
    assert fresh.required_component_ids == ["mattress"]
    assert product.model_dump() == before
    product.assembly.parts[0].use_evidence[0].observed_at = REFRESHED_AT + timedelta(seconds=1)
    with pytest.raises(ValueError, match="newer"):
        refresh_ikea_product(product, _html(source), observed_at=REFRESHED_AT)
