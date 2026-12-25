"""Official English text for exact IKEA Germany articles, without changing numeric facts."""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import urlsplit

from roomcraft_schema.catalogue import CatalogueProduct, Evidence

from .catalogue import centimetres
from .catalogue_sources import _ikea_dimensions, _IkeaMeasurements, _JsonLd, _length, _products


@dataclass(frozen=True)
class EnglishProductText:
    """Source-matched display text. Retailer prose remains untrusted data."""

    product_id: str
    title: str
    colour_label: str | None
    evidence: Evidence


def _text(value: object, limit: int) -> str | None:
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("unsupported English source text")
    result = " ".join(unicodedata.normalize("NFC", value).split())
    if not result or len(result) > limit:
        raise ValueError("empty or oversized English source text")
    return result


def ikea_english_text(
    product: CatalogueProduct, page: str, *, url: str, observed_at: datetime
) -> EnglishProductText:
    """Match official English identity and dimensions, retaining the German-market facts."""
    location = urlsplit(url)
    article = product.variant_id.replace(".", "")
    if (
        product.retailer_id != "ikea_de"
        or location.scheme != "https"
        or location.netloc != "www.ikea.com"
        or location.query
        or location.fragment
        or not re.fullmatch(r"/de/en/p/[a-z0-9-]+-s?" + article + r"/?", location.path)
        or len(page.encode("utf-8")) > 10_000_000
    ):
        raise ValueError("English source must identify the exact IKEA Germany article")
    parser = _JsonLd()
    parser.feed(page)
    matches = []
    for script in parser.scripts:
        try:
            value = json.loads(script, parse_float=str)
        except ValueError:
            continue
        matches.extend(
            item
            for item in _products(value)
            if str(item.get("mpn", "")).replace(".", "") == article
        )
    if len(matches) != 1:
        raise ValueError("English source needs exactly one matching article")
    raw = matches[0]
    measurements = _IkeaMeasurements()
    measurements.feed(page)
    labels = {
        "Width": "Breite",
        "Depth": "Tiefe",
        "Length": "Länge",
        "Diameter": "Durchmesser",
        "Height": "Höhe",
        "Height with feet": "Höhe mit Füßen",
    }
    assembled = {labels[key]: value for key, value in measurements.values.items() if key in labels}

    def dimension_evidence(locator: str, facts: object) -> Evidence:
        return Evidence(
            url=url,
            observed_at=observed_at,
            locator=locator,
            excerpt=json.dumps(facts, ensure_ascii=False, separators=(",", ":")),
        )

    english_dimensions = _ikea_dimensions(
        {field: raw.get(field) for field in ("width", "depth", "height")},
        assembled,
        dimension_evidence,
        category=product.category,
    )
    if product.dimensions is not None:
        for field in ("width", "depth", "height"):
            source = (
                getattr(english_dimensions, field)
                if english_dimensions is not None
                else _length(raw.get(field))
            )
            if source is not None and centimetres(source) != centimetres(
                getattr(product.dimensions, field)
            ):
                raise ValueError("English and German assembled dimensions disagree")
    title = _text(raw.get("name"), 240)
    if title is None:
        raise ValueError("English product name is missing")
    colour = None
    if " - " in title:
        colour = title.split(" - ", 1)[1]
        colour = re.sub(r"[ ]+[0-9]+(?:[.,][0-9]+)?(?:x[0-9]+(?:[.,][0-9]+)?)*[ ]*cm$", "", colour)
        colour = _text(colour, 160)
    retained = [
        {"id": "jsonld_name", "value": title},
        {"id": "jsonld_material", "value": _text(raw.get("material"), 500)},
        {"id": "jsonld_description", "value": _text(raw.get("description"), 1500)},
    ]
    record = {
        "language": "en",
        "method": "official_ikea_germany",
        "article_number": article,
        "retained_fields": [field for field in retained if field["value"] is not None],
    }
    if "Height with feet" in measurements.values:
        record["installed_height_comparison"] = {
            "jsonld_height": raw.get("height"),
            "source_label": "Height with feet",
            "source_value": measurements.values["Height with feet"],
            "scope": "Compared assembled height; German-market dimensions remain unchanged.",
        }
    return EnglishProductText(
        product_id=product.id,
        title=title,
        colour_label=colour,
        evidence=Evidence(
            url=url,
            observed_at=observed_at,
            locator="Exact English Product JSON-LD article/name/material/description",
            excerpt=json.dumps(record, ensure_ascii=False, separators=(",", ":")),
        ),
    )


def apply_english_text(product: CatalogueProduct, text: EnglishProductText) -> CatalogueProduct:
    """Replace display text and clear approval. Source prices and geometry stay intact."""
    if text.product_id != product.id:
        raise ValueError("English text belongs to a different product")
    return product.model_copy(
        deep=True,
        update={
            "title": text.title,
            "approval": None,
            "use_evidence": [
                evidence
                for evidence in product.use_evidence
                if evidence.locator != text.evidence.locator
            ]
            + [text.evidence],
        },
    )
