"""Refresh candidates from explicitly acquired source pages; never auto-approve observations.

This is an offline transformation, not a crawler or a scheduling service. Acquisition errors
leave the old snapshot intact and do not advance its timestamps. A successful parse replaces
source-derived fields, including missing fields, and requires review before solver eligibility.
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from pydantic import ValidationError

from roomcraft_schema.catalogue import CatalogueFile, CatalogueProduct

from .catalogue_sources import extract_ikea_candidate, extract_jysk_candidate
from .catalogue_store import CatalogueStoreError, read_catalogue_file


def refresh_ikea_product(
    original: CatalogueProduct, page: str, *, observed_at: datetime
) -> CatalogueProduct:
    """Compatibility entry point for an explicitly IKEA-only refresh."""
    if original.retailer_id != "ikea_de":
        raise ValueError("refresh adapter supports IKEA Germany only")
    return refresh_product(original, page, observed_at=observed_at)


def refresh_product(
    original: CatalogueProduct, page: str, *, observed_at: datetime
) -> CatalogueProduct:
    """Create an unapproved exact-variant observation without mutating the archived product.

    Category/access/clearance evidence and component IDs remain available for review.
    Completeness and installation conclusions reset along with approval.
    No old price/dimension/stock fact fills a missing source field. Image hashes are cleared
    even for the same URL: fresh image bytes must be acquired and hashed before embedding reuse.
    """
    original = CatalogueProduct.model_validate(original.model_dump())
    extractors = {"ikea_de": extract_ikea_candidate, "jysk_de": extract_jysk_candidate}
    extractor = extractors.get(original.retailer_id)
    if extractor is None:
        raise ValueError("unsupported retailer refresh adapter")
    if observed_at.tzinfo is None or observed_at.utcoffset() is None:
        raise ValueError("observation timestamp must include a timezone")
    if observed_at > datetime.now(UTC):
        raise ValueError("observation cannot be in the future")
    observations = [
        original.identity_evidence,
        original.dimensions.evidence if original.dimensions else None,
        original.price.evidence if original.price else None,
        original.availability.evidence if original.availability else None,
        *original.use_evidence,
    ]
    if original.fulfilment is not None:
        terms = original.fulfilment
        observations.extend(
            price.evidence
            for price in (terms.reference_price, terms.surcharge)
            if price is not None
        )
        for package in terms.packages:
            observations.extend((package.evidence, package.dimensions.evidence))
    if original.wall_anchoring is not None:
        observations.append(original.wall_anchoring.evidence)
    if original.assembly is not None:
        from .catalogue_assembly import assembly_sources

        observations.extend(assembly_sources(original.assembly))
    if any(evidence and evidence.observed_at > observed_at for evidence in observations):
        raise ValueError("refresh cannot replace a newer observation")
    fresh = extractor(
        page,
        url=str(original.product_url),
        variant_id=original.variant_id,
        category=original.category,
        observed_at=observed_at,
    )
    payload = original.model_dump()
    for field in (
        "title",
        "identity_evidence",
        "dimensions",
        "price",
        "availability",
        "image_url",
        "use_evidence",
        "fulfilment",
    ):
        payload[field] = getattr(fresh, field)
    payload["approval"] = None
    payload["image_sha256"] = None
    # Installation and completeness are conclusions about these exact source notes. A fresh
    # warning or newly excluded component must never inherit an old positive conclusion.
    payload["installation"] = None
    payload["wall_anchoring"] = None
    # A base-page refresh does not re-observe its separately purchased components.
    payload["assembly"] = None
    payload["complete_for_use"] = None
    payload["allowed_bed_access_profiles"] = []
    # Fulfilment above comes only from the fresh adapter result. Missing new package,
    # reference-price and surcharge observations cannot inherit old conclusions.
    return CatalogueProduct.model_validate(payload)


def refresh_catalogue_product(
    catalogue: CatalogueFile, product_id: str, page: str, *, observed_at: datetime
) -> CatalogueFile:
    """Replace exactly one product observation, retaining policy, tariffs and other products."""
    catalogue = CatalogueFile.model_validate(catalogue.model_dump())
    original = next((p for p in catalogue.products if p.id == product_id), None)
    if original is None:
        raise ValueError("unknown catalogue product")
    fresh = refresh_product(original, page, observed_at=observed_at)
    catalogue.products = [fresh if p.id == product_id else p for p in catalogue.products]
    return catalogue


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalogue", type=Path)
    parser.add_argument("product_id")
    parser.add_argument("html", type=Path)
    parser.add_argument("--observed-at", required=True, help="Actual source acquisition timestamp")
    parser.add_argument(
        "--output", type=Path, required=True, help="New file; never overwrite input"
    )
    args = parser.parse_args()
    try:
        catalogue = read_catalogue_file(args.catalogue)
        with args.html.open("rb") as handle:
            raw = handle.read(10_000_001)
        if len(raw) > 10_000_000:
            raise ValueError("source page exceeds the parser resource limit")
        refreshed = refresh_catalogue_product(
            catalogue,
            args.product_id,
            raw.decode("utf-8"),
            observed_at=datetime.fromisoformat(args.observed_at),
        )
        with args.output.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(refreshed.model_dump_json(indent=2) + "\n")
        print(json.dumps({"status": "needs_review", "product_id": args.product_id}))
        return 0
    except (ValueError, OSError, ValidationError, CatalogueStoreError) as exc:
        print(json.dumps({"status": "error", "code": type(exc).__name__}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
