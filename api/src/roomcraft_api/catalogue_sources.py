"""Offline candidate extraction from explicitly acquired IKEA Germany and JYSK product pages.

This module does not crawl, approve records, infer delivery fees or execute page code.
Recurring acquisition permissions and other retailer formats are separate work.
"""

from __future__ import annotations

import argparse
import json
import re
from collections.abc import Callable, Iterator
from datetime import UTC, date, datetime, time, timedelta
from fractions import Fraction
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

from roomcraft_schema.catalogue import (
    AvailabilityEvidence,
    CatalogueProduct,
    DimensionsEvidence,
    Evidence,
    PriceEvidence,
    SourceLength,
)

from .catalogue_packaging import extract_ikea_packaging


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
        or not re.search(
            r"-s?" + expected + r"/$", location.path + ("" if location.path.endswith("/") else "/")
        )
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
    measurements = _IkeaMeasurements()
    measurements.feed(page)
    dimensions = _ikea_dimensions(raw_dims, measurements.values, evidence, category=category)
    notes = _IkeaUseNotes()
    notes.feed(page)
    notes.close()
    offer = raw.get("offers")
    if isinstance(offer, list):
        offer = offer[0] if len(offer) == 1 else None
    price = availability = None
    if isinstance(offer, dict) and _has_type(offer, "Offer"):
        offered_url = offer.get("url")
        if offered_url is not None and str(offered_url).rstrip("/") != url.rstrip("/"):
            raise ValueError("offer identifies a different product URL")
        price = _offer_price(offer, evidence)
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
        fulfilment=extract_ikea_packaging(
            page,
            variant_id=expected,
            combination=bool(re.search(r"-s[0-9]{8}/?$", location.path)),
            evidence=evidence,
        ),
        use_evidence=[evidence("#" + section, note) for section, note in notes.notes().items()],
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
        if _has_type(value, "ProductGroup"):
            yield from _products(value.get("hasVariant", []))


class _IkeaUseNotes(HTMLParser):
    """Capture only source component/safety sections, never navigation or customer reviews.

    A missing mounting warning does not establish freestanding use. The extractor never
    classifies installation, completeness or clearance; a content-bound review must do that.
    """

    sections = {
        "SEC_product-details-good-to-know",
        "SEC_product-details-safety-and-compliance",
    }
    void = {
        "area",
        "base",
        "br",
        "col",
        "embed",
        "hr",
        "img",
        "input",
        "link",
        "meta",
        "param",
        "source",
        "track",
        "wbr",
    }

    def __init__(self) -> None:
        super().__init__()
        self.stack: list[str] = []
        self.section: str | None = None
        self.chunks: dict[str, list[str]] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        identity = dict(attrs).get("id")
        if identity in self.sections:
            if self.section or identity in self.chunks:
                raise ValueError("duplicate or nested IKEA use-requirement section")
            self.section = identity
            self.chunks[identity] = []
        if self.section and tag not in self.void:
            self.stack.append(tag)

    def handle_endtag(self, tag: str) -> None:
        if self.section and tag not in self.void:
            if not self.stack or self.stack[-1] != tag:
                raise ValueError("malformed IKEA use-requirement section")
            self.stack.pop()
            if tag in {"p", "div", "li", "span"}:
                self.chunks[self.section].append(" ")
            if not self.stack:
                self.section = None

    def handle_data(self, data: str) -> None:
        if self.section and not any(tag in {"script", "style"} for tag in self.stack):
            self.chunks[self.section].append(data)

    def notes(self) -> dict[str, str]:
        if self.section:
            raise ValueError("unclosed IKEA use-requirement section")
        return {
            key: note
            for key, chunks in self.chunks.items()
            if (note := " ".join("".join(chunks).split()))
        }


class _IkeaMeasurements(HTMLParser):
    """Read only the assembled list, never the similarly named packaging list."""

    def __init__(self) -> None:
        super().__init__()
        self.values: dict[str, str] = {}
        self.in_list = False
        self.field: str | None = None
        self.row: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        classes = (dict(attrs).get("class") or "").split()
        if tag == "ul" and "pipf-measurements-tab__measurement-list" in classes:
            self.in_list = True
        if not self.in_list:
            return
        if tag == "li":
            self.row = {}
        for name in ("name", "value"):
            if tag == "span" and "pipf-measurements-tab__measurement-" + name in classes:
                self.field = name

    def handle_data(self, data: str) -> None:
        if self.in_list and self.field:
            self.row[self.field] = self.row.get(self.field, "") + data

    def handle_endtag(self, tag: str) -> None:
        if tag == "span":
            self.field = None
        if tag == "li" and self.in_list and "name" in self.row:
            # Preserve a named but empty/missing value so validation cannot overlook it.
            name, value = (self.row.get(key, "").strip() for key in ("name", "value"))
            if name in self.values and self.values[name] != value:
                raise ValueError("conflicting assembled measurements")
            self.values[name] = value
        if tag == "ul":
            self.in_list = False


def _cm(length: SourceLength) -> Fraction:
    return Fraction(length.value) * {"cm": 1, "mm": Fraction(1, 10), "m": 100}[length.unit]


def _ikea_dimensions(
    raw: dict[str, object],
    measurements: dict[str, str],
    evidence: Callable[[str, object], Evidence],
    *,
    category: str | None = None,
) -> DimensionsEvidence | None:
    lengths = {field: _length(raw[field]) for field in ("width", "depth", "height")}
    diameter = _length(measurements.get("Durchmesser"))
    if diameter is not None and category in {"side_table", "coffee_table"}:
        for field in ("width", "depth"):
            if lengths[field] is not None and _cm(lengths[field]) != _cm(diameter):
                raise ValueError("JSON-LD footprint and assembled diameter disagree")
            lengths[field] = diameter
    for field, labels in (("width", ("Breite",)), ("depth", ("Tiefe", "Länge"))):
        value = next((measurements[label] for label in labels if label in measurements), None)
        measured = _length(value)
        if measured is not None:
            if lengths[field] is not None and _cm(lengths[field]) != _cm(measured):
                raise ValueError("JSON-LD and assembled footprint measurements disagree")
            lengths[field] = measured
    height_labels = ("Höhe", "Höhe max.", "Max. Höhe", "Höhe mit Füßen")
    supplied_heights: list[object] = [
        measurements[key] for key in height_labels if key in measurements
    ]
    if raw["height"] is not None:
        supplied_heights.append(raw["height"])
    heights = []
    for supplied in supplied_heights:
        height = _length(supplied)
        # A malformed installed/maximum height must not fall back to a smaller body height.
        if height is None or _cm(height) <= 0:
            if category == "bed_mattress":
                raise ValueError("invalid assembled mattress height")
            raise ValueError("invalid assembled overall height")
        heights.append(height)
    thickness = None
    # Only an explicit caller classification makes mattress thickness an overall height.
    # Titles and generic board/material thickness must never supply this interpretation.
    if category == "bed_mattress" and "Stärke" in measurements:
        thickness = _length(measurements["Stärke"])
        if thickness is None or _cm(thickness) <= 0:
            raise ValueError("invalid assembled mattress thickness")
        for height in heights:
            if _cm(height) != _cm(thickness):
                raise ValueError("mattress height and thickness measurements disagree")
        heights.append(thickness)
    # Bare bed-frame envelope only; mattresses/slats and all components still need review.
    if not heights and {"Kopfteilhöhe", "Fußteilhöhe"}.issubset(measurements):
        bounds = [_length(measurements[key]) for key in ("Kopfteilhöhe", "Fußteilhöhe")]
        if all(bound is not None for bound in bounds):
            heights.extend(bounds)
    lengths["height"] = max(heights, key=_cm) if heights else None
    if not all(lengths.values()):
        return None
    locator = (
        "Product JSON-LD plus assembled Maße; largest supplied overall height; "
        "adjustment range requires review; source axes retained"
    )
    facts = {"json_ld": raw, "assembled_measurements": measurements}
    if diameter is not None and category in {"side_table", "coffee_table"}:
        facts["footprint_mapping"] = (
            "Exact assembled diameter bounds both floor axes "
            "as a conservative square; no curved furniture geometry is introduced."
        )
    if thickness is not None:
        locator = "Product JSON-LD plus assembled Maße; bed_mattress Stärke maps to overall height"
        facts["height_mapping"] = {"category": category, "source_label": "Stärke"}
    return DimensionsEvidence(
        **lengths,
        kind="assembled",
        evidence=evidence(locator, facts),
    )


def _price_time(value: object, *, end_of_date: bool = False) -> datetime | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("unsupported price validity timestamp")
    if re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}Z?", value):
        day = date.fromisoformat(value.removesuffix("Z"))
        if end_of_date:
            day += timedelta(days=1)
        timezone = UTC if value.endswith("Z") else ZoneInfo("Europe/Berlin")
        return datetime.combine(day, time(), tzinfo=timezone)
    instant = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("price validity timestamp requires timezone")
    return instant


def _offer_price(
    offer: dict[str, object], evidence: Callable[[str, object], Evidence]
) -> PriceEvidence | None:
    if any(
        key in offer for key in ("validForMemberTier", "eligibleCustomerType", "eligibleQuantity")
    ):
        return None
    selected = offer
    if "price" not in offer:
        specs = offer.get("priceSpecification", [])
        specs = specs if isinstance(specs, list) else [specs]
        candidates = [
            spec
            for spec in specs
            if isinstance(spec, dict)
            and _has_type(spec, "UnitPriceSpecification")
            and "priceType" not in spec
            and not any(
                key in spec
                for key in ("validForMemberTier", "eligibleCustomerType", "eligibleQuantity")
            )
        ]
        if len(candidates) != 1:
            return None
        selected = candidates[0]
    amount, currency = selected.get("price"), selected.get("priceCurrency")
    if amount is None or currency is None:
        return None
    start = selected.get("validFrom", offer.get("validFrom"))
    end = selected.get("validThrough", offer.get("priceValidUntil", offer.get("validThrough")))
    return PriceEvidence(
        amount=str(amount),
        currency=currency,
        valid_from=_price_time(start),
        valid_until=_price_time(end, end_of_date=True),
        evidence=evidence(
            "Public Offer price/validity; member, quantity and strikethrough prices excluded",
            {"price": amount, "priceCurrency": currency, "validFrom": start, "validThrough": end},
        ),
    )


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


class _JyskMeasurements(HTMLParser):
    """Read the explicitly mounted dimensions row, not packaging or a title's size shorthand."""

    def __init__(self) -> None:
        super().__init__()
        self.field: str | None = None
        self.row: dict[str, str] = {}
        self.values: list[str] = []
        self.use_notes: dict[str, str] = {}

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag == "tr":
            self.row = {}
        if tag in ("th", "td"):
            self.field = tag

    def handle_data(self, data: str) -> None:
        if self.field:
            self.row[self.field] = self.row.get(self.field, "") + data

    def handle_endtag(self, tag: str) -> None:
        if tag in ("th", "td"):
            self.field = None
        if tag == "tr" and self.row.get("th", "").strip() == "Größe montiert":
            self.values.append(self.row.get("td", "").strip())
        if tag == "tr" and self.row.get("th", "").strip() in {
            "Art",
            "Montagestatus",
            "Eigenschaften",
            "Funktionen",
            "Inklusive",
            "Sicherheit",
            "Größe unmontiert",
            "Gewicht",
            "Anzahl der Pakete",
        }:
            key = self.row["th"].strip()
            value = " ".join(self.row.get("td", "").split())
            if key in self.use_notes and value != self.use_notes[key]:
                raise ValueError("conflicting JYSK use-requirement rows")
            if value:
                self.use_notes[key] = value


def extract_jysk_candidate(
    page: str, *, url: str, variant_id: str, observed_at: datetime, category: str | None = None
) -> CatalogueProduct:
    """Exact JYSK Germany variant; mounted table overrides its unreliable JSON-LD dimensions.

    The actual ASTRUP page labels its 120 cm length as JSON-LD height. Preserve that conflict
    in the evidence; do not accept JSON-LD-only sizes or infer dimensions from the product title.
    Every candidate still requires the normal product/policy/delivery review.
    """
    location = urlparse(url)
    if (
        location.scheme != "https"
        or location.netloc != "jysk.de"
        or location.query
        or location.fragment
        or re.fullmatch(r"[0-9]{5,12}", variant_id) is None
        or len(page) > 10_000_000
    ):
        raise ValueError("expected an exact JYSK Germany product URL and SKU")
    parser = _JsonLd()
    parser.feed(page)
    matches = []
    for script in parser.scripts:
        try:
            value = json.loads(script, parse_float=str)
        except json.JSONDecodeError:
            continue
        matches.extend(
            product for product in _products(value) if str(product.get("sku")) == variant_id
        )
    if len(matches) != 1:
        raise ValueError("source must contain exactly one matching JYSK variant")
    raw = matches[0]
    offer = raw.get("offers")
    if (
        not isinstance(offer, dict)
        or not _has_type(offer, "Offer")
        or str(offer.get("url", "")).rstrip("/") != url.rstrip("/")
    ):
        raise ValueError("JYSK offer must identify the exact supplied page URL")

    def evidence(locator: str, facts: object) -> Evidence:
        return Evidence(
            url=url,
            observed_at=observed_at,
            locator=locator,
            excerpt=json.dumps(facts, ensure_ascii=False, separators=(",", ":")),
        )

    measurements = _JyskMeasurements()
    measurements.feed(page)
    values = set(measurements.values)
    if len(values) > 1:
        raise ValueError("conflicting JYSK mounted-dimension rows")
    dimensions = None
    mounted = next(iter(values), None)
    if mounted:
        fields = [
            re.fullmatch(r"(Breite|Länge|Tiefe|Höhe): ([0-9]+(?:[.,][0-9]+)?) cm", field)
            for field in mounted.split(", ")
        ]
        lengths = {field[1]: field[2] for field in fields if field is not None}
        if (
            len(fields) == len(lengths) == 3
            and all(field is not None for field in fields)
            and set(lengths) in ({"Breite", "Tiefe", "Höhe"}, {"Breite", "Länge", "Höhe"})
        ):
            dimensions = DimensionsEvidence(
                width=_length(lengths["Breite"] + " cm"),
                depth=_length(lengths["Tiefe" if "Tiefe" in lengths else "Länge"] + " cm"),
                height=_length(lengths["Höhe"] + " cm"),
                kind="assembled",
                evidence=evidence(
                    "Größe montiert table; source axes retained; JSON-LD dimensions not used",
                    {
                        "mounted": mounted,
                        "json_ld_not_used": {
                            key: raw.get(key) for key in ("width", "depth", "height")
                        },
                    },
                ),
            )
        else:
            circular = re.fullmatch(
                r"Durchmesser: ([0-9]+(?:[.,][0-9]+)?) cm, "
                r"Höhe: ([0-9]+(?:[.,][0-9]+)?) cm",
                mounted,
            )
            if circular and category in {"side_table", "coffee_table"}:
                diameter = _length(circular[1] + " cm")
                dimensions = DimensionsEvidence(
                    width=diameter,
                    depth=diameter,
                    height=_length(circular[2] + " cm"),
                    kind="assembled",
                    evidence=evidence(
                        "Größe montiert diameter and height; conservative square floor envelope",
                        {
                            "mounted": mounted,
                            "mapping": "Exact assembled diameter bounds both floor axes. "
                            "This is a square envelope, not curved furniture geometry.",
                        },
                    ),
                )
    images = raw.get("image")
    image = images[0] if isinstance(images, list) and images else images
    stock = offer.get("availability")
    availability = None
    if stock is not None:
        availability = AvailabilityEvidence(
            state="unavailable"
            if str(stock).split("/")[-1] in {"OutOfStock", "Discontinued"}
            else "unknown",
            postal_codes=[],
            evidence=evidence("Exact-variant Offer availability", {"availability": stock}),
        )
    return CatalogueProduct(
        id="jysk_" + variant_id,
        retailer_id="jysk_de",
        variant_id=variant_id,
        product_url=url,
        title=raw.get("name"),
        category=category,
        image_url=image,
        identity_evidence=evidence(
            "ProductGroup exact variant SKU/name", {"sku": variant_id, "name": raw.get("name")}
        ),
        dimensions=dimensions,
        price=_offer_price(offer, evidence),
        availability=availability,
        use_evidence=[
            evidence("Technical table: " + key, note)
            for key, note in measurements.use_notes.items()
        ],
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Extract an unapproved candidate from a saved page."
    )
    parser.add_argument("html", type=Path)
    parser.add_argument("--url", required=True)
    parser.add_argument("--variant", required=True)
    parser.add_argument("--retailer", choices=("ikea_de", "jysk_de"), default="ikea_de")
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
    extractor = extract_ikea_candidate if args.retailer == "ikea_de" else extract_jysk_candidate
    candidate = extractor(
        args.html.read_text(encoding="utf-8"),
        url=args.url,
        variant_id=args.variant,
        observed_at=observed,
        category=args.category,
    )
    print(candidate.model_dump_json(indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
