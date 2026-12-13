"""Authored fixtures and synthetic approvals; never actual human/source review."""

from __future__ import annotations

import hashlib
import json
import sys
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import test_catalogue_store
from catalogue_fixtures import NOW, OBSERVED, approve_record
from pydantic import HttpUrl
from test_catalogue_store import Database

from roomcraft_api.catalogue import catalogue_snapshot_id, review_hash, validate_catalogue
from roomcraft_api.catalogue_expiry import expiry_report
from roomcraft_api.catalogue_renewal import (
    PageReceipt,
    apply_renewal_review,
    main,
    prepare_price_renewal,
    prepare_stock_renewal,
)
from roomcraft_api.catalogue_sources import extract_ikea_candidate
from roomcraft_api.catalogue_store import CatalogueStore, ConcurrentCatalogueUpdate
from roomcraft_schema.catalogue import Approval, CatalogueFile

URL = "https://www.ikea.com/de/de/p/synthetic-shelf-12345678/"
STOCK_URL = "https://api.salesitem.ingka.com/availabilities/ru/de?itemNos=12345678&zip=80331"
database = test_catalogue_store.database


def _hash(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def page(*, price: str = "59.99", width: str = "80 cm", note: str = "Fixed shelf.") -> bytes:
    raw = {
        "@type": "Product",
        "mpn": "123.456.78",
        "name": "Synthetic shelf",
        "width": width,
        "depth": "28 cm",
        "height": "202 cm",
        "image": "https://example.test/image.jpg",
        "offers": {
            "@type": "Offer",
            "url": URL,
            "price": price,
            "priceCurrency": "EUR",
            "availability": "https://schema.org/InStock",
        },
    }
    return (
        '<script type="application/ld+json">'
        + json.dumps(raw)
        + "</script>"
        + f'<div id="SEC_product-details-good-to-know"><p>{note}</p></div>'
    ).encode()


@pytest.fixture
def reviewed(catalogue: CatalogueFile) -> CatalogueFile:
    original = catalogue.products[0]
    parsed = extract_ikea_candidate(
        page(price="49.99").decode(),
        url=URL,
        variant_id="12345678",
        observed_at=OBSERVED,
        category=original.category,
    )
    parsed.style_tags = original.style_tags
    parsed.clearance = original.clearance
    parsed.access_sides = original.access_sides
    parsed.access_evidence = original.access_evidence
    parsed.complete_for_use = True
    parsed.installation = "freestanding"
    parsed.availability = original.availability
    parsed.image_sha256 = "sha256:" + "a" * 64
    parsed.delivery_rule_id = original.delivery_rule_id
    catalogue.products = [parsed]
    catalogue.delivery_rules[0].rule.retailer_id = "ikea_de"
    approve_record(parsed)
    approve_record(catalogue.delivery_rules[0])
    return catalogue


def receipt(catalogue: CatalogueFile, raw: bytes, stamp: datetime = NOW) -> PageReceipt:
    product = catalogue.products[0]
    return PageReceipt.model_validate(
        {
            "product_id": product.id,
            "retailer_id": product.retailer_id,
            "variant_id": product.variant_id,
            "input_product_sha256": _hash(product.model_dump_json().encode()),
            "request_url": URL,
            "final_url": URL,
            "observed_at": stamp,
            "status": "needs_review",
            "error": None,
            "requests": [
                {
                    "request_url": URL,
                    "finished_at": stamp,
                    "http_status": 200,
                    "body_sha256": _hash(raw),
                    "body_complete": True,
                    "error": None,
                }
            ],
        }
    )


def synthetic_review(pending: CatalogueFile, stamp: datetime = NOW) -> Approval:
    return Approval(
        content_hash=review_hash(pending.products[0]),
        reviewed_by="synthetic_operator",
        reviewed_at=stamp,
        rationale="Authored regression assertion; no human approval.",
    )


def test_price_renewal_is_content_bound_and_preserves_archived_structure(
    reviewed: CatalogueFile,
) -> None:
    before = reviewed.model_dump_json()
    raw = page()
    pending = prepare_price_renewal(reviewed, reviewed.products[0].id, raw, receipt(reviewed, raw))
    assert pending.products[0].approval is None
    old, new = reviewed.products[0].model_dump(), pending.products[0].model_dump()
    for field in old.keys() - {"price", "approval"}:
        assert old[field] == new[field]
    assert pending.products[0].price.evidence.observed_at == NOW
    assert _hash(raw) in pending.products[0].price.evidence.excerpt
    assert not validate_catalogue(pending, postal_code="80331", as_of=NOW).assessments[0].eligible
    approved = apply_renewal_review(
        pending, pending.products[0].id, synthetic_review(pending), as_of=NOW
    )
    assert validate_catalogue(approved, postal_code="80331", as_of=NOW).assessments[0].eligible
    assert reviewed.model_dump_json() == before


@pytest.mark.parametrize(
    "change",
    [
        "dimensions",
        "missing_dimensions",
        "use_notes",
        "missing_notes",
        "image",
        "title",
        "packages",
        "unavailable",
    ],
)
def test_changed_or_absent_page_structure_refuses_renewal(
    reviewed: CatalogueFile, change: str
) -> None:
    raw = page()
    if change == "dimensions":
        raw = page(width="81 cm")
    elif change == "missing_dimensions":
        raw = raw.replace(b'"width": "80 cm",', b"")
    elif change == "use_notes":
        raw = page(note="A drawer extends.")
    elif change == "missing_notes":
        raw = raw.split(b"<div")[0]
    elif change == "image":
        raw = raw.replace(b"image.jpg", b"other.jpg")
    elif change == "title":
        raw = raw.replace(b"Synthetic shelf", b"Different shelf")
    elif change == "packages":
        from roomcraft_schema.catalogue import FulfilmentEvidence

        reviewed.products[0].fulfilment = FulfilmentEvidence(packages_complete=True)
        approve_record(reviewed.products[0])
    else:
        raw = raw.replace(b"InStock", b"OutOfStock")
    before = reviewed.model_dump_json()
    with pytest.raises(ValueError):
        prepare_price_renewal(reviewed, reviewed.products[0].id, raw, receipt(reviewed, raw))
    assert reviewed.model_dump_json() == before


@pytest.mark.parametrize(
    "change", ["sku", "hash", "failed", "incomplete", "future", "old", "input"]
)
def test_bad_acquisition_cannot_renew_dates(reviewed: CatalogueFile, change: str) -> None:
    raw = page()
    evidence = receipt(reviewed, raw)
    if change == "sku":
        evidence.variant_id = "12345679"
    elif change == "hash":
        raw += b"changed bytes"
    elif change == "failed":
        evidence.requests[0].http_status = 503
    elif change == "incomplete":
        evidence.requests[0].body_complete = False
    elif change == "input":
        evidence.input_product_sha256 = "sha256:" + "0" * 64
    else:
        evidence.observed_at = (
            datetime.now(UTC) + timedelta(days=1) if change == "future" else OBSERVED
        )
        evidence.requests[0].finished_at = evidence.observed_at
    before = reviewed.model_dump_json()
    with pytest.raises(ValueError):
        prepare_price_renewal(reviewed, reviewed.products[0].id, raw, evidence)
    assert reviewed.model_dump_json() == before


@pytest.mark.parametrize(
    "change",
    [
        "prior_approval",
        "blank_reviewer",
        "blank_rationale",
        "future",
        "before_source",
        "changed_price",
    ],
)
def test_review_cannot_approve_other_content_or_invent_chronology(
    reviewed: CatalogueFile, change: str
) -> None:
    raw = page()
    pending = prepare_price_renewal(reviewed, reviewed.products[0].id, raw, receipt(reviewed, raw))
    approval = synthetic_review(pending)
    if change == "prior_approval":
        approval = reviewed.products[0].approval
    elif change == "blank_reviewer":
        approval.reviewed_by = " "
    elif change == "blank_rationale":
        approval.rationale = " "
    elif change == "future":
        approval.reviewed_at = NOW + timedelta(seconds=1)
    elif change == "before_source":
        approval.reviewed_at = NOW - timedelta(seconds=1)
    else:
        pending.products[0].price.amount = "10"
    with pytest.raises(ValueError):
        apply_renewal_review(pending, pending.products[0].id, approval, as_of=NOW)
    assert pending.products[0].approval is None


def stock(stamp: datetime) -> bytes:
    return json.dumps(
        {
            "timestamp": stamp.isoformat(),
            "availabilities": [
                {
                    "itemKey": {"itemNo": "12345678", "itemType": "ART"},
                    "classUnitKey": {"classUnitCode": "DE", "classUnitType": "RU"},
                    "zipCode": "80331",
                    "availableForHomeDelivery": True,
                    "buyingOption": {"homeDelivery": {"range": {"inRange": True}}},
                }
            ],
        }
    ).encode()


def test_stock_renewal_preserves_structure_and_cached_response_age(reviewed: CatalogueFile) -> None:
    pending = prepare_stock_renewal(
        reviewed,
        reviewed.products[0].id,
        stock(NOW),
        source_url=STOCK_URL,
        postal_code="80331",
        observed_at=NOW + timedelta(minutes=1),
    )
    assert pending.products[0].availability.evidence.observed_at == NOW
    for field in reviewed.products[0].model_dump().keys() - {"availability", "approval"}:
        assert getattr(pending.products[0], field) == getattr(reviewed.products[0], field)
    approved = apply_renewal_review(
        pending, pending.products[0].id, synthetic_review(pending), as_of=NOW
    )
    expired = validate_catalogue(approved, postal_code="80331", as_of=NOW + timedelta(hours=3))
    assert not expired.assessments[0].eligible
    assert "STALE" in {issue.code for issue in expired.assessments[0].issues}


def test_renewal_does_not_extend_other_expired_commercial_facts(reviewed: CatalogueFile) -> None:
    raw = page()
    later = NOW + timedelta(days=2)
    pending = prepare_price_renewal(
        reviewed, reviewed.products[0].id, raw, receipt(reviewed, raw, later)
    )
    approved = apply_renewal_review(
        pending, pending.products[0].id, synthetic_review(pending, later), as_of=later
    )
    assessment = validate_catalogue(approved, postal_code="80331", as_of=later).assessments[0]
    assert not assessment.eligible
    assert {issue.field for issue in assessment.issues if issue.code == "STALE"} >= {
        "availability",
        "delivery",
    }


def test_price_renewal_preserves_assembly_and_its_component_expiry(reviewed: CatalogueFile) -> None:
    from test_catalogue_assembly import make_assembly

    make_assembly(reviewed)
    product = reviewed.products[0]
    product.assembly.dimensions.height = product.dimensions.height.model_copy(deep=True)
    product.assembly.parts[0].price.evidence.observed_at = OBSERVED - timedelta(days=2)
    approve_record(product)
    raw = page()
    pending = prepare_price_renewal(reviewed, product.id, raw, receipt(reviewed, raw))
    assert pending.products[0].assembly == product.assembly
    approved = apply_renewal_review(pending, product.id, synthetic_review(pending), as_of=NOW)
    result = validate_catalogue(approved, postal_code="80331", as_of=NOW).assessments[0]
    assert not result.eligible and result.snapshot is None
    assert any(
        issue.field == "assembly.mattress.price" and issue.code == "STALE"
        for issue in result.issues
    )
    report = expiry_report(approved, postal_code="80331", as_of=NOW)
    assert any(
        row["owner_id"].endswith("/mattress") and row["state"] == "stale"
        for row in report["observations"]
    )


def test_renewed_base_price_is_charged_without_renewing_component_prices(
    reviewed: CatalogueFile,
) -> None:
    from test_catalogue_assembly import make_assembly

    make_assembly(reviewed)
    product = reviewed.products[0]
    product.assembly.dimensions.height = product.dimensions.height.model_copy(deep=True)
    product.assembly.parts[0].dimensions.depth.value = "20"
    component_observed = OBSERVED - timedelta(hours=11)
    product.assembly.parts[0].price.evidence.observed_at = component_observed
    approve_record(product)
    raw = page(price="79.99")
    pending = prepare_price_renewal(reviewed, product.id, raw, receipt(reviewed, raw))
    approved = apply_renewal_review(pending, product.id, synthetic_review(pending), as_of=NOW)
    result = validate_catalogue(approved, postal_code="80331", as_of=NOW).assessments[0]
    assert result.eligible, result.issues
    assert result.snapshot.price_cents == 7999 + 2 * 2000
    assert [line.price_checked_at for line in result.snapshot.purchase_lines] == [
        NOW.date(),
        component_observed.date(),
    ]
    assert approved.products[0].assembly == product.assembly


def test_changed_prior_mechanics_cannot_inherit_old_review(reviewed: CatalogueFile) -> None:
    reviewed.products[0].clearance.extent.value = "100"
    raw = page()
    with pytest.raises(ValueError, match="prior reviewed"):
        prepare_price_renewal(reviewed, reviewed.products[0].id, raw, receipt(reviewed, raw))


def test_enriched_manual_and_shipping_price_evidence_remains_dated(reviewed: CatalogueFile) -> None:
    from roomcraft_schema.catalogue import FulfilmentEvidence

    product = reviewed.products[0]
    manual = product.use_evidence[0].model_copy(deep=True)
    manual.url = HttpUrl("https://example.test/manual")
    manual.locator = "Authored separately reviewed assembly/mechanism notes"
    product.use_evidence.append(manual)
    product.fulfilment = FulfilmentEvidence(
        reference_price=product.price.model_copy(deep=True),
        surcharge=product.price.model_copy(deep=True),
    )
    approve_record(product)
    raw = page()
    pending = prepare_price_renewal(reviewed, product.id, raw, receipt(reviewed, raw))
    assert pending.products[0].fulfilment == product.fulfilment
    assert pending.products[0].use_evidence == product.use_evidence
    assert pending.products[0].price.evidence.observed_at == NOW


def test_expiry_report_current_time_and_exact_boundary(reviewed: CatalogueFile) -> None:
    before = reviewed.model_dump_json()
    report = expiry_report(reviewed, postal_code="80331")
    assert (
        abs((datetime.now(UTC) - datetime.fromisoformat(report["assessed_at"])).total_seconds()) < 5
    )
    limit = OBSERVED + timedelta(hours=reviewed.policy.max_availability_age_hours)
    boundary = expiry_report(reviewed, postal_code="80331", as_of=limit)
    assert (
        next(x for x in boundary["observations"] if x["field"] == "availability")["state"]
        == "within_age_limit"
    )
    stale = expiry_report(reviewed, postal_code="80331", as_of=limit + timedelta(microseconds=1))
    assert not stale["products"][0]["eligible"]
    future = expiry_report(reviewed, postal_code="80331", as_of=OBSERVED - timedelta(seconds=1))
    assert all(row["state"] == "future" for row in future["observations"])
    assert reviewed.model_dump_json() == before


def test_price_validity_is_exclusive_in_expiry_report(reviewed: CatalogueFile) -> None:
    reviewed.products[0].price.valid_until = NOW
    report = expiry_report(reviewed, postal_code="80331", as_of=NOW)
    validity = next(row for row in report["observations"] if row["field"] == "price.valid_until")
    assert validity["state"] == "expired" and validity["expiry_exclusive"]


def test_cli_requires_final_run_and_operator_review_and_refuses_overwrite(
    reviewed: CatalogueFile,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    original, source, output = [
        tmp_path / name for name in ("old.json", "page.body", "pending.json")
    ]
    original.write_text(reviewed.model_dump_json())
    source.write_bytes(page())
    receipts = tmp_path / "receipts"
    receipts.mkdir()
    receipt_path = receipts / "000.json"
    receipt_path.write_text(receipt(reviewed, page()).model_dump_json())
    argv = [
        "renewal",
        "price",
        str(original),
        reviewed.products[0].id,
        str(source),
        "--receipt",
        str(receipt_path),
        "--output",
        str(output),
    ]
    monkeypatch.setattr(sys, "argv", argv)
    assert main() == 1 and not output.exists()
    manifest = {
        "kind": "catalogue_acquisition_review_run_v1",
        "finished_at": NOW.isoformat(),
        "reviewable": True,
        "code_changed_during_run": False,
        "receipts": [{"path": "receipts/000.json", "sha256": _hash(receipt_path.read_bytes())}],
    }
    (tmp_path / "manifest.json").write_text(json.dumps(manifest))
    assert main() == 0
    pending = CatalogueFile.model_validate_json(output.read_bytes())
    assert pending.products[0].approval is None
    first = output.read_bytes()
    assert main() == 1 and output.read_bytes() == first
    review_file = tmp_path / "review.json"
    review_file.write_text(synthetic_review(pending).model_dump_json())
    argv[-1] = str(tmp_path / "approved.json")
    argv += ["--approval", str(review_file)]
    assert main() == 0
    assert (
        CatalogueFile.model_validate_json((tmp_path / "approved.json").read_bytes())
        .products[0]
        .approval
    )
    assert CatalogueFile.model_validate_json(original.read_bytes()) == reviewed


def test_reviewed_renewal_concurrency_and_rollback(
    database: Database,
    reviewed: CatalogueFile,
) -> None:
    raw = page()
    pending = prepare_price_renewal(reviewed, reviewed.products[0].id, raw, receipt(reviewed, raw))
    approved = apply_renewal_review(
        pending, pending.products[0].id, synthetic_review(pending), as_of=NOW
    )
    with database.connect() as connection:
        store = CatalogueStore(connection)
        old_id = store.import_catalogue(reviewed, expected_current=None)
        competing = reviewed.model_copy(deep=True)
        competing.products[0].title = "Another operator's change"
        competing_id = store.import_catalogue(competing, expected_current=old_id)
        with pytest.raises(ConcurrentCatalogueUpdate):
            store.import_catalogue(approved, expected_current=old_id)
        assert store.current_id() == competing_id
        with pytest.raises(RuntimeError):
            with connection.transaction():
                store.import_catalogue(approved, expected_current=competing_id)
                raise RuntimeError("abort renewal transaction")
        assert store.current_id() == competing_id
        renewed_id = store.import_catalogue(approved, expected_current=competing_id)
        assert store.load(old_id) == reviewed
        assert store.import_catalogue(store.load(old_id), expected_current=renewed_id) == old_id
        assert store.load(renewed_id) == approved
        assert catalogue_snapshot_id(store.load(old_id)) == old_id
        assert not expiry_report(
            store.load(old_id), postal_code="80331", as_of=NOW + timedelta(days=2)
        )["products"][0]["eligible"]
