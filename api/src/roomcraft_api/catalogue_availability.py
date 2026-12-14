"""Offline postcode availability observations from the public IKEA product-page response.

This adapter neither fetches the endpoint nor quotes a delivery service. Store stock cannot
stand in for home delivery; an observation never approves a product or promises order stock.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal
from urllib.parse import parse_qs, urlsplit

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, StrictBool, StrictStr

from roomcraft_schema.catalogue import AvailabilityEvidence, CatalogueProduct, Evidence

MAX_SOURCE_BYTES = 2_000_000


class _ProviderObject(BaseModel):
    # Ignore unrelated provider fields, never use them as instructions or catalogue facts.
    model_config = ConfigDict(extra="ignore")


class _ItemKey(_ProviderObject):
    itemNo: Annotated[StrictStr, Field(pattern=r"^[0-9]{8}$")]
    itemType: StrictStr


class _UnitKey(_ProviderObject):
    classUnitCode: StrictStr
    classUnitType: StrictStr


class _Range(_ProviderObject):
    inRange: StrictBool


class _HomeAvailability(_ProviderObject):
    limitedDeliveryMethods: StrictBool | None = None
    parcel: StrictBool | None = None
    updateDateTime: AwareDatetime | None = None


class _HomeDelivery(_ProviderObject):
    range: _Range | None = None
    availability: _HomeAvailability | None = None
    updateDateTime: AwareDatetime | None = None


class _BuyingOptions(_ProviderObject):
    homeDelivery: _HomeDelivery | None = None


class _Availability(_ProviderObject):
    itemKey: _ItemKey
    classUnitKey: _UnitKey
    zipCode: Annotated[StrictStr, Field(pattern=r"^[0-9]{5}$")] | None = None
    availableForHomeDelivery: StrictBool | None = None
    buyingOption: _BuyingOptions | None = None


class _Response(_ProviderObject):
    availabilities: list[_Availability] = Field(max_length=1000)
    timestamp: AwareDatetime


def _object(pairs: list[tuple[str, object]]) -> dict[str, object]:
    value = {}
    for key, child in pairs:
        if key in value:
            raise ValueError("duplicate source key")
        value[key] = child
    return value


def _read_object(content: bytes) -> dict[str, object]:
    if len(content) > MAX_SOURCE_BYTES:
        raise ValueError("availability source exceeds resource limit")
    value = json.loads(content, object_pairs_hook=_object)
    if not isinstance(value, dict):
        raise ValueError("availability source must be an object")
    json.dumps(value, allow_nan=False)
    return value


def _check_url(url: str, variant_id: str, postal_code: str) -> None:
    source = urlsplit(url)
    query = parse_qs(source.query, keep_blank_values=True)
    if (
        source.scheme != "https"
        or source.netloc != "api.salesitem.ingka.com"
        or source.path != "/availabilities/ru/de"
        or source.fragment
        or set(query) - {"itemNos", "zip", "stores", "expand"}
        or any(len(values) != 1 for values in query.values())
        or query.get("itemNos") != [variant_id]
        or query.get("zip") != [postal_code]
    ):
        raise ValueError("source URL must identify the exact German article and postcode")


def enrich_ikea_availability(
    original: CatalogueProduct,
    content: bytes,
    *,
    source_url: str,
    postal_code: str,
    observed_at: datetime,
    item_type: Literal["ART", "SPR"] = "ART",
) -> CatalogueProduct:
    """Return a new unapproved observation, preserving other product facts and image identity.

    Caller must supply bytes and actual acquisition time from the website's public request.
    The provider's response timestamp is retained as the observation age, so replaying older
    bytes cannot make them fresh. Internal update times are retained too. Full source bytes
    should be kept with the SHA-256 receipt outside Git; headers/cookies are not evidence.
    Combination stock requires an explicit SPR source interpretation by the importer; it
    never supplies missing components or stock for a separately bought mattress/base.
    """
    original = CatalogueProduct.model_validate(original.model_dump())
    if original.retailer_id != "ikea_de" or not re.fullmatch(r"[0-9]{8}", original.variant_id):
        raise ValueError("requires an exact IKEA Germany article")
    if item_type not in ("ART", "SPR"):
        raise ValueError("requires an explicit ART or SPR source item type")
    if not re.fullmatch(r"[0-9]{5}", postal_code):
        raise ValueError("requires an explicit German postcode")
    if observed_at.tzinfo is None or observed_at.utcoffset() is None:
        raise ValueError("acquisition time must include a timezone")
    if observed_at > datetime.now(UTC):
        raise ValueError("acquisition cannot be in the future")
    _check_url(source_url, original.variant_id, postal_code)
    response = _Response.model_validate(_read_object(content))
    if response.timestamp > observed_at:
        raise ValueError("response cannot postdate acquisition")
    if original.availability and response.timestamp < original.availability.evidence.observed_at:
        raise ValueError("response cannot replace a newer availability observation")
    matches = [
        record
        for record in response.availabilities
        if record.itemKey.itemNo == original.variant_id
        and record.itemKey.itemType == item_type
        and record.classUnitKey.classUnitType == "RU"
        and record.classUnitKey.classUnitCode == "DE"
        and record.zipCode == postal_code
    ]
    if len(matches) != 1:
        raise ValueError("requires exactly one matching home-delivery postcode record")
    match = matches[0]
    home = match.buyingOption.homeDelivery if match.buyingOption else None
    if match.availableForHomeDelivery is True and (
        home is None or home.range is None or not home.range.inRange
    ):
        raise ValueError("positive availability lacks consistent home-delivery range")
    dates = [home.updateDateTime] if home else []
    if home and home.availability:
        dates.append(home.availability.updateDateTime)
    if any(stamp and stamp > response.timestamp for stamp in dates):
        raise ValueError("stock update cannot postdate its response")
    state = (
        "unknown"
        if match.availableForHomeDelivery is None
        else "available"
        if match.availableForHomeDelivery
        else "unavailable"
    )
    excerpt = {
        "response_sha256": "sha256:" + hashlib.sha256(content).hexdigest(),
        "acquired_at": observed_at.isoformat(),
        "response_timestamp": response.timestamp.isoformat(),
        "record": match.model_dump(mode="json", exclude_none=True),
        "scope": (
            "Postcode home-delivery observation only; "
            "no quantity reservation, fee or specific service quotation."
        ),
    }
    original.availability = AvailabilityEvidence(
        state=state,
        postal_codes=[postal_code],
        evidence=Evidence(
            url=source_url,
            observed_at=response.timestamp,
            locator=(
                f"Public product-page availability response: exact {item_type} item, RU DE, zipCode"
            ),
            excerpt=json.dumps(excerpt, ensure_ascii=False, separators=(",", ":")),
        ),
    )
    original.approval = None
    return original


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidate", type=Path)
    parser.add_argument("response", type=Path)
    parser.add_argument("--source-url", required=True)
    parser.add_argument("--postal-code", required=True)
    parser.add_argument("--item-type", choices=("ART", "SPR"), default="ART")
    parser.add_argument("--observed-at", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        with args.candidate.open("rb") as handle:
            candidate = CatalogueProduct.model_validate(
                _read_object(handle.read(MAX_SOURCE_BYTES + 1))
            )
        with args.response.open("rb") as handle:
            content = handle.read(MAX_SOURCE_BYTES + 1)
        result = enrich_ikea_availability(
            candidate,
            content,
            source_url=args.source_url,
            postal_code=args.postal_code,
            observed_at=datetime.fromisoformat(args.observed_at),
            item_type=args.item_type,
        )
        with args.output.open("x", encoding="utf-8", newline="\n") as handle:
            handle.write(result.model_dump_json(indent=2) + chr(10))
        print(json.dumps({"status": "needs_review", "product_id": result.id}))
        return 0
    except (ValueError, OSError, RecursionError) as exc:
        print(json.dumps({"status": "error", "code": type(exc).__name__}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
