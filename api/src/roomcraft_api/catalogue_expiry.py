"""Read-only operator expiry report; default assessment uses the actual current UTC time."""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path

from roomcraft_schema.catalogue import CatalogueFile, Evidence, PriceEvidence

from .catalogue import validate_catalogue
from .catalogue_store import CatalogueStoreError, read_catalogue_file


def expiry_report(
    catalogue: CatalogueFile, *, postal_code: str, as_of: datetime | None = None
) -> dict:
    """Report freshness deadlines alongside authoritative eligibility, without renewing facts.

    Age limits are inclusive; price valid_until is exclusive. The earliest deadline is
    advisory: an unreviewed, unavailable or incomplete product can fail before that date.
    """
    now = as_of or datetime.now(UTC)
    if now.tzinfo is None or now.utcoffset() is None:
        raise ValueError("assessment timestamp must include a timezone")
    catalogue = CatalogueFile.model_validate(catalogue.model_dump())
    assessment = validate_catalogue(catalogue, postal_code=postal_code, as_of=now)
    observations = []

    def add(owner: str, field: str, evidence: Evidence, hours: int) -> None:
        expires = evidence.observed_at + timedelta(hours=hours)
        observations.append(
            {
                "owner_id": owner,
                "field": field,
                "source_url": str(evidence.url),
                "observed_at": evidence.observed_at.isoformat(),
                "expires_at": expires.isoformat(),
                "expiry_exclusive": False,
                "state": "future"
                if evidence.observed_at > now
                else "stale"
                if now > expires
                else "within_age_limit",
            }
        )

    def price(owner: str, field: str, value: PriceEvidence) -> None:
        add(owner, field, value.evidence, catalogue.policy.max_price_age_hours)
        if value.valid_until is not None:
            observations.append(
                {
                    "owner_id": owner,
                    "field": field + ".valid_until",
                    "source_url": str(value.evidence.url),
                    "observed_at": value.evidence.observed_at.isoformat(),
                    "expires_at": value.valid_until.isoformat(),
                    "expiry_exclusive": True,
                    "state": "expired" if now >= value.valid_until else "before_expiry",
                }
            )

    for product in catalogue.products:
        purchases = [(product.id, product)]
        if product.assembly:
            purchases += [
                (product.id + "/" + part.product_id, part) for part in product.assembly.parts
            ]
        for owner, purchase in purchases:
            if purchase.price:
                price(owner, "price", purchase.price)
            if purchase.availability:
                add(
                    owner,
                    "availability",
                    purchase.availability.evidence,
                    catalogue.policy.max_availability_age_hours,
                )
            if purchase.fulfilment:
                for field in ("reference_price", "surcharge"):
                    value = getattr(purchase.fulfilment, field)
                    if value:
                        price(owner, "fulfilment." + field, value)
    for tariff in catalogue.delivery_rules:
        add(tariff.id, "delivery", tariff.evidence, catalogue.policy.max_delivery_age_hours)
    return {
        "snapshot_id": assessment.snapshot_id,
        "assessed_at": now.isoformat(),
        "postal_code": postal_code,
        "observations": observations,
        "products": [
            {
                "product_id": item.product_id,
                "eligible": item.eligible,
                "issues": [issue.model_dump(mode="json") for issue in item.issues],
            }
            for item in assessment.assessments
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalogue", type=Path)
    parser.add_argument("--postal-code", required=True)
    parser.add_argument("--at", help="Explicit historical ISO timestamp; default is current UTC")
    args = parser.parse_args()
    try:
        report = expiry_report(
            read_catalogue_file(args.catalogue),
            postal_code=args.postal_code,
            as_of=datetime.fromisoformat(args.at) if args.at else None,
        )
        print(json.dumps(report, indent=2))
        return 0 if all(product["eligible"] for product in report["products"]) else 1
    except (ValueError, OSError, CatalogueStoreError) as exc:
        print(json.dumps({"status": "error", "code": type(exc).__name__}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
