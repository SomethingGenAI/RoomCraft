"""Offline candidate extraction from explicitly acquired IKEA Germany product pages.

This module does not crawl, approve records, infer delivery fees or execute page code.
Recurring acquisition permissions and other retailer formats are separate work.
"""

from __future__ import annotations

import argparse
import json
import re
from collections.abc import Iterator
from datetime import UTC, datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse

from roomcraft_schema.catalogue import (
    AvailabilityEvidence,
    CatalogueProduct,
    DimensionsEvidence,
    Evidence,
    PriceEvidence,
    SourceLength,
)


class _JsonLd(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.active = False
        self.current: list[str] = []
        self.scripts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "script":
            self.active = (dict(attrs).get("type") or "").lower() == "application/ld+json"
            self.current = []

    def handle_data(self, data: str) -> None:
        if self.active:
            self.current.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script" and self.active:
            self.scripts.append("".join(self.current))
            self.active = False


def extract_ikea_candidate(
    page: str, *, url: str, variant_id: str, observed_at: datetime, category: str | None = None
) -> CatalogueProduct:
    """Extract one exact variant. Every output remains unapproved and incomplete."""
    expected = _variant(variant_id)
    location = urlparse(url)
    if (
        location.scheme != "https"
        or location.netloc != "www.ikea.com"
        or not location.path.startswith("/de/de/p/")
        or not location.path.rstrip("/").endswith("-" + expected)
    ):
        raise ValueError("source must be the exact IKEA Germany variant URL")
    if len(page) > 10_000_000:
        raise ValueError("source page exceeds the parser resource limit")
    parser = _JsonLd()
    parser.feed(page)
    matches = []
    for script in parser.scripts:
        try:
            value = json.loads(script, parse_float=str)
        except json.JSONDecodeError:
            continue
        for product in _products(value):
            try:
                found = _variant(str(product.get("mpn", "")))
            except ValueError:
                continue
            if found == expected:
                matches.append(product)
    if len(matches) != 1:
        raise ValueError("source must contain exactly one matching Product JSON-LD record")
    raw = matches[0]
    name = raw.get("name")
    if not isinstance(name, str) or not name:
        raise ValueError("product name is missing")

    def evidence(locator: str, facts: object) -> Evidence:
        return Evidence(
            url=url,
            observed_at=observed_at,
            locator=locator,
            excerpt=json.dumps(facts, ensure_ascii=False, separators=(",", ":")),
        )

    raw_dims = {field: raw.get(field) for field in ("width", "depth", "height")}
    lengths = [_length(raw_dims[field]) for field in ("width", "depth", "height")]
    dimensions = None
    if all(length is not None for length in lengths):
        dimensions = DimensionsEvidence(
            width=lengths[0],
            depth=lengths[1],
            height=lengths[2],
            kind="assembled",
            evidence=evidence("Product JSON-LD width/depth/height", raw_dims),
        )
    offer = raw.get("offers")
    if isinstance(offer, list):
        offer = offer[0] if len(offer) == 1 else None
    price = availability = None
    if isinstance(offer, dict) and _has_type(offer, "Offer"):
        offered_url = offer.get("url")
        if offered_url is not None and str(offered_url).rstrip("/") != url.rstrip("/"):
            raise ValueError("offer identifies a different product URL")
        amount = offer.get("price")
        currency = offer.get("priceCurrency")
        if amount is not None and currency is not None:
            price = PriceEvidence(
                amount=str(amount),
                currency=currency,
                evidence=evidence(
                    "Product JSON-LD offers.price/priceCurrency",
                    {"price": amount, "priceCurrency": currency},
                ),
            )
        stock = offer.get("availability")
        if stock is not None:
            unavailable = stock in (
                "https://schema.org/OutOfStock",
                "https://schema.org/Discontinued",
                "http://schema.org/OutOfStock",
                "http://schema.org/Discontinued",
            )
            availability = AvailabilityEvidence(
                state="unavailable" if unavailable else "unknown",
                postal_codes=[],
                evidence=evidence(
                    "Product JSON-LD offers.availability",
                    {"availability": stock, "shippingDetails": offer.get("shippingDetails")},
                ),
            )
    raw_image = raw.get("image")
    if isinstance(raw_image, list):
        raw_image = raw_image[0] if raw_image else None
    image = raw_image.get("contentUrl") if isinstance(raw_image, dict) else raw_image
    return CatalogueProduct(
        id="ikea_" + expected,
        retailer_id="ikea_de",
        variant_id=expected,
        product_url=url,
        title=name,
        category=category,
        image_url=image,
        identity_evidence=evidence(
            "Product JSON-LD exact variant and dimensions",
            {"mpn": raw.get("mpn"), "name": name, **raw_dims},
        ),
        dimensions=dimensions,
        price=price,
        availability=availability,
    )


def _variant(value: str) -> str:
    if not re.fullmatch(r"(?:[0-9]{8}|[0-9]{3}[.][0-9]{3}[.][0-9]{2})", value):
        raise ValueError("expected an eight-digit IKEA variant")
    return value.replace(".", "")


def _has_type(value: dict[str, object], kind: str) -> bool:
    raw = value.get("@type")
    return kind in raw if isinstance(raw, list) else raw == kind


def _products(value: object) -> Iterator[dict[str, object]]:
    if isinstance(value, list):
        for child in value:
            yield from _products(child)
    elif isinstance(value, dict):
        if _has_type(value, "Product"):
            yield value
        if "@graph" in value:
            yield from _products(value["@graph"])


def _length(raw: object) -> SourceLength | None:
    if isinstance(raw, str):
        match = re.fullmatch(r"([0-9]{1,9}(?:[.,][0-9]{1,6})?) *(mm|cm|m)", raw)
        if match:
            return SourceLength(value=match[1].replace(",", "."), unit=match[2])
    elif isinstance(raw, dict):
        unit = raw.get("unitCode", raw.get("unitText"))
        if not isinstance(unit, str):
            return None
        unit = {"CMT": "cm", "MMT": "mm", "MTR": "m"}.get(unit, unit)
        if unit in ("mm", "cm", "m") and "value" in raw:
            return SourceLength(value=str(raw["value"]), unit=unit)
    return None


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract an unapproved candidate from a saved page."
    )
    parser.add_argument("html", type=Path)
    parser.add_argument("--url", required=True)
    parser.add_argument("--variant", required=True)
    parser.add_argument("--category")
    parser.add_argument(
        "--observed-at", required=True, help="Actual page acquisition timestamp, including timezone"
    )
    args = parser.parse_args()
    observed = datetime.fromisoformat(args.observed_at)
    if observed.tzinfo is None or observed.utcoffset() is None:
        raise ValueError("observation timestamp must include a timezone")
    if observed > datetime.now(UTC):
        raise ValueError("observation cannot be in the future")
    candidate = extract_ikea_candidate(
        args.html.read_text(),
        url=args.url,
        variant_id=args.variant,
        observed_at=observed,
        category=args.category,
    )
    print(candidate.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
