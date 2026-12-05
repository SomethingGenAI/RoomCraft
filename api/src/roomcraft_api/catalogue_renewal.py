"""Offline, operator-reviewed price/stock renewal; no fetch, approval service or import.

General refresh stays destructive. This path never renews retained structural dates.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Literal

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, HttpUrl, StrictBool, StrictInt

from roomcraft_schema.catalogue import Approval, CatalogueFile, CatalogueProduct
from roomcraft_schema.common import StrictModel
from roomcraft_schema.embeddings import ContentHash

from .catalogue import catalogue_snapshot_id, review_hash
from .catalogue_availability import enrich_ikea_availability
from .catalogue_refresh import refresh_product
from .catalogue_store import CatalogueStoreError, read_catalogue_file


class _ReceiptModel(BaseModel):
    model_config = ConfigDict(extra="ignore")


class _PageAttempt(_ReceiptModel):
    request_url: str
    finished_at: AwareDatetime
    http_status: StrictInt
    body_sha256: str
    body_complete: StrictBool
    error: str | None


class PageReceipt(_ReceiptModel):
    """Existing acquisition receipt supplied by the trusted local operator."""

    product_id: str
    retailer_id: str
    variant_id: str
    input_product_sha256: str
    request_url: str
    final_url: str
    observed_at: AwareDatetime
    status: Literal["needs_review"]
    error: None
    requests: list[_PageAttempt]


class SavedPageCapture(StrictModel):
    """Operator assertion for already permitted saved source; no HTTP success invented."""

    source_url: HttpUrl
    observed_at: AwareDatetime
    source_sha256: ContentHash
    complete: StrictBool
    captured_by: str = Field(min_length=1, max_length=120)
    method: Literal["saved_html", "browser_dom", "saved_json"]

    def validate_bytes(self, page: bytes, *, source_url: str) -> None:
        """Bind bytes and actual capture time to one exact source without granting permission."""
        if (
            not self.complete
            or not self.captured_by.strip()
            or str(self.source_url).rstrip("/") != source_url.rstrip("/")
            or self.source_sha256 != _hash(page)
            or self.observed_at > datetime.now(UTC)
        ):
            raise ValueError("capture must bind complete bytes, exact source and actual timestamp")


class _ReceiptIdentity(_ReceiptModel):
    path: str
    sha256: str


class _AcquisitionManifest(_ReceiptModel):
    kind: Literal["catalogue_acquisition_review_run_v1"]
    finished_at: AwareDatetime
    reviewable: StrictBool
    code_changed_during_run: StrictBool
    receipts: list[_ReceiptIdentity]


def _hash(raw: bytes) -> str:
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _without_dates(value: object) -> object:
    if isinstance(value, dict):
        return {key: _without_dates(child) for key, child in value.items() if key != "observed_at"}
    if isinstance(value, list):
        return [_without_dates(child) for child in value]
    return value


def _product(catalogue: CatalogueFile, product_id: str) -> CatalogueProduct:
    product = next((p for p in catalogue.products if p.id == product_id), None)
    if product is None:
        raise ValueError("unknown catalogue product")
    if (
        product.approval is None
        or product.approval.content_hash != review_hash(product)
        or product.approval.reviewed_at > datetime.now(UTC)
    ):
        raise ValueError("renewal requires an unchanged prior reviewed product")
    return product


def prepare_price_renewal(
    catalogue: CatalogueFile, product_id: str, page: bytes, receipt: PageReceipt
) -> CatalogueFile:
    """Renew only price from an exact acquired page; clear approval.

    Parsed structural content must match without dates. Separately reviewed assembly,
    mechanics, installation, access and image bytes remain historical evidence. Absent
    or changed page structure requires general refresh and a complete new review.
    """
    catalogue = CatalogueFile.model_validate(catalogue.model_dump())
    receipt = PageReceipt.model_validate(receipt.model_dump())
    original = _product(catalogue, product_id)
    attempt = receipt.requests[-1] if receipt.requests else None
    if (
        (receipt.product_id, receipt.retailer_id, receipt.variant_id)
        != (original.id, original.retailer_id, original.variant_id)
        or receipt.input_product_sha256 != _hash(original.model_dump_json().encode())
        or receipt.request_url != str(original.product_url)
        or receipt.final_url.rstrip("/") != str(original.product_url).rstrip("/")
        or attempt is None
        or attempt.request_url != receipt.final_url
        or attempt.http_status != 200
        or not attempt.body_complete
        or attempt.error is not None
        or attempt.finished_at != receipt.observed_at
        or attempt.body_sha256 != _hash(page)
    ):
        raise ValueError("receipt must bind a complete successful exact-product fetch")
    return _prepare_price(catalogue, original, page, receipt.observed_at)


def prepare_saved_price_renewal(
    catalogue: CatalogueFile, product_id: str, page: bytes, capture: SavedPageCapture
) -> CatalogueFile:
    """Apply the same structural checks to a permitted saved page with explicit provenance."""
    catalogue = CatalogueFile.model_validate(catalogue.model_dump())
    capture = SavedPageCapture.model_validate(capture.model_dump())
    original = _product(catalogue, product_id)
    if capture.method == "saved_json":
        raise ValueError("price renewal needs a saved HTML/DOM page")
    capture.validate_bytes(page, source_url=str(original.product_url))
    return _prepare_price(catalogue, original, page, capture.observed_at)


def _prepare_price(
    catalogue: CatalogueFile, original: CatalogueProduct, page: bytes, observed_at: datetime
) -> CatalogueFile:
    fresh = refresh_product(original, page.decode("utf-8"), observed_at=observed_at)
    old, new = original.model_dump(mode="json"), fresh.model_dump(mode="json")
    for field in ("title", "dimensions", "image_url"):
        if field in ("dimensions", "image_url") and not new[field]:
            raise ValueError(f"price-only renewal lacks structural evidence: {field}")
        if _without_dates(old[field]) != _without_dates(new[field]):
            raise ValueError(f"price-only renewal changes structural evidence: {field}")
    # Compare the page parser's construction/safety sections, not separately retained
    # manual interpretations or literal attribute review. Those remain dated evidence
    # for the operator to inspect, and cannot be re-observed from the base page.
    old_notes = [
        note
        for note in old["use_evidence"]
        if note["url"] == str(original.product_url)
        and note["locator"].startswith("#SEC_product-details-")
    ]
    if not fresh.use_evidence or _without_dates(old_notes) != _without_dates(new["use_evidence"]):
        raise ValueError("price-only renewal lacks or changes page construction/safety notes")
    # Package structure is sourced on the page; separate regular-price/surcharge evidence
    # is retained unchanged. Missing packages cannot inherit an old positive conclusion.
    for field, default in (("packages", []), ("packages_complete", False)):
        prior = old["fulfilment"][field] if old["fulfilment"] else default
        latest = new["fulfilment"][field] if new["fulfilment"] else default
        if _without_dates(prior) != _without_dates(latest):
            raise ValueError("price-only renewal lacks or changes package structure")
    if fresh.price is None or original.price is None:
        raise ValueError("price-only renewal requires old and new price evidence")
    if fresh.price.evidence.observed_at <= original.price.evidence.observed_at:
        raise ValueError("price renewal requires a newer observation")
    if (
        fresh.availability
        and fresh.availability.state == "unavailable"
        and original.availability
        and original.availability.state != "unavailable"
    ):
        raise ValueError("new page contradicts prior stock; use general refresh")
    # Exact source bytes become part of the existing content-bound product review.
    fresh.price.evidence.excerpt = json.dumps(
        {"source_sha256": _hash(page), "source_excerpt": fresh.price.evidence.excerpt},
        ensure_ascii=False,
        separators=(",", ":"),
    )
    original.price = fresh.price
    original.approval = None
    return CatalogueFile.model_validate(catalogue.model_dump())


def prepare_stock_renewal(
    catalogue: CatalogueFile,
    product_id: str,
    response: bytes,
    *,
    source_url: str,
    postal_code: str,
    observed_at: datetime,
    item_type: Literal["ART", "SPR"] = "ART",
) -> CatalogueFile:
    """Reuse exact-postcode parsing; price and structural dates remain intact."""
    catalogue = CatalogueFile.model_validate(catalogue.model_dump())
    original = _product(catalogue, product_id)
    fresh = enrich_ikea_availability(
        original,
        response,
        source_url=source_url,
        postal_code=postal_code,
        observed_at=observed_at,
        item_type=item_type,
    )
    catalogue.products = [fresh if p.id == product_id else p for p in catalogue.products]
    return catalogue


def apply_renewal_review(
    pending: CatalogueFile, product_id: str, approval: Approval, *, as_of: datetime | None = None
) -> CatalogueFile:
    """Attach an explicit operator assertion to exact content; never generate one."""
    pending = CatalogueFile.model_validate(pending.model_dump())
    approval = Approval.model_validate(approval.model_dump())
    product = next((p for p in pending.products if p.id == product_id), None)
    if product is None or product.approval is not None:
        raise ValueError("requires a pending renewal product")
    stamps = [evidence["observed_at"] for evidence in _evidence_dicts(product.model_dump())]
    if (
        approval.content_hash != review_hash(product)
        or not approval.reviewed_by.strip()
        or not approval.rationale.strip()
        or approval.reviewed_at > (as_of or datetime.now(UTC))
        or any(stamp > approval.reviewed_at for stamp in stamps)
    ):
        raise ValueError("review must name an operator and bind content after its observations")
    product.approval = approval
    return pending


def _evidence_dicts(value: object) -> list[dict]:
    if isinstance(value, dict):
        if "observed_at" in value:
            return [value]
        return [item for child in value.values() for item in _evidence_dicts(child)]
    if isinstance(value, list):
        return [item for child in value for item in _evidence_dicts(child)]
    return []


def _read(path: Path, limit: int) -> bytes:
    with path.open("rb") as handle:
        raw = handle.read(limit + 1)
    if len(raw) > limit:
        raise ValueError("renewal input exceeds resource limit")
    return raw


def read_acquisition_receipt(path: Path) -> PageReceipt:
    """Validate a receipt against its unchanged completed acquisition manifest."""
    raw = _read(path, 1_000_000)
    # An interrupted or code-changing run cannot become reviewable via one success receipt.
    manifest = _AcquisitionManifest.model_validate_json(
        _read(path.parent.parent / "manifest.json", 2_000_000)
    )
    if (
        not manifest.reviewable
        or manifest.code_changed_during_run
        or sum(
            item.sha256 == _hash(raw) and item.path == "receipts/" + path.name
            for item in manifest.receipts
        )
        != 1
    ):
        raise ValueError("receipt requires its unchanged final acquisition manifest")
    return PageReceipt.model_validate_json(raw)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=("price", "stock"))
    parser.add_argument("catalogue", type=Path)
    parser.add_argument("product_id")
    parser.add_argument("source", type=Path)
    parser.add_argument("--receipt", type=Path, help="Successful acquisition receipt for price")
    parser.add_argument("--source-url", help="Exact availability URL for stock")
    parser.add_argument("--postal-code")
    parser.add_argument("--observed-at", help="Actual stock acquisition timestamp")
    parser.add_argument("--item-type", choices=("ART", "SPR"), default="ART")
    parser.add_argument("--approval", type=Path, help="Actual operator's Approval JSON")
    parser.add_argument("--output", type=Path, required=True, help="New catalogue file")
    args = parser.parse_args()
    try:
        catalogue = read_catalogue_file(args.catalogue)
        raw = _read(args.source, 10_000_000 if args.kind == "price" else 2_000_000)
        if args.kind == "price":
            if args.receipt is None:
                raise ValueError("price renewal requires its acquisition receipt")
            pending = prepare_price_renewal(
                catalogue,
                args.product_id,
                raw,
                read_acquisition_receipt(args.receipt),
            )
        else:
            if not all((args.source_url, args.postal_code, args.observed_at)):
                raise ValueError("stock renewal requires source, postcode and acquisition time")
            pending = prepare_stock_renewal(
                catalogue,
                args.product_id,
                raw,
                source_url=args.source_url,
                postal_code=args.postal_code,
                observed_at=datetime.fromisoformat(args.observed_at),
                item_type=args.item_type,
            )
        product = next(p for p in pending.products if p.id == args.product_id)
        original = next(p for p in catalogue.products if p.id == args.product_id)
        changes = [
            {
                "field": field,
                "before": original.model_dump(mode="json")[field],
                "after": product.model_dump(mode="json")[field],
            }
            for field in ("price", "availability")
            if getattr(original, field) != getattr(product, field)
        ]
        content_hash = review_hash(product)
        if args.approval:
            pending = apply_renewal_review(
                pending,
                args.product_id,
                Approval.model_validate_json(_read(args.approval, 100_000)),
            )
        with args.output.open("x", encoding="utf-8") as handle:
            handle.write(pending.model_dump_json(indent=2) + "\n")
        print(
            json.dumps(
                {
                    "status": "operator_review_recorded" if args.approval else "needs_review",
                    "product_id": args.product_id,
                    "variant_id": product.variant_id,
                    "content_hash": content_hash,
                    "expected_current": catalogue_snapshot_id(catalogue),
                    "source_sha256": _hash(raw),
                    "changes": changes,
                }
            )
        )
        return 0
    except (ValueError, OSError, RecursionError, CatalogueStoreError) as exc:
        print(json.dumps({"status": "error", "code": type(exc).__name__}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
