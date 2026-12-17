"""Authored ProductGroup and technical-table fragments, not retailer facts."""

import json
from datetime import UTC, datetime
from itertools import permutations

import pytest

from roomcraft_api.catalogue_sources import extract_jysk_candidate

URL = "https://jysk.de/buro/schreibtische/synthetic-product"
WHEN = datetime(2026, 11, 28, tzinfo=UTC)


def _page(*, sibling: bool = False, mounted: bool = True, duplicate: bool = False) -> str:
    product = {
        "@type": "Product",
        "sku": "3650044",
        "name": "Synthetic desk 60x120",
        "height": {"@type": "QuantitativeValue", "value": "120", "unitText": "cm"},
        "width": {"@type": "QuantitativeValue", "value": "60", "unitText": "cm"},
        "image": ["https://example.test/image.jpg"],
        "offers": {
            "@type": "Offer",
            "url": URL if not sibling else URL + "-sibling",
            "price": "35",
            "priceCurrency": "EUR",
        },
    }
    group = {"@type": "ProductGroup", "hasVariant": [product, product] if duplicate else [product]}
    label = "Größe montiert" if mounted else "Größe unmontiert"
    return (
        '<script type="application/ld+json">'
        + json.dumps(group)
        + "</script>"
        + f"<table><tr><th>{label}</th>"
        + "<td>Breite: 60 cm, Länge: 120 cm, Höhe: 75 cm</td></tr></table>"
    )


def test_mounted_table_not_incorrect_jsonld_defines_dimensions() -> None:
    result = extract_jysk_candidate(_page(), url=URL, variant_id="3650044", observed_at=WHEN)
    assert result.dimensions.height.value == "75" and result.dimensions.depth.value == "120"
    assert '"value":"120"' in result.dimensions.evidence.excerpt
    assert result.price.amount == "35" and result.approval is None
    assert result.availability is None and result.delivery_rule_id is None


def test_unmounted_dimensions_cannot_establish_fit() -> None:
    result = extract_jysk_candidate(
        _page(mounted=False), url=URL, variant_id="3650044", observed_at=WHEN
    )
    assert result.dimensions is None


@pytest.mark.parametrize("order", list(permutations(["Breite", "Höhe", "Tiefe"])))
@pytest.mark.parametrize("depth_label", ["Tiefe", "Länge"])
def test_mounted_axes_follow_their_labels_in_any_order(
    order: tuple[str, str, str], depth_label: str
) -> None:
    lengths = {"Breite": "56", "Höhe": "23", "Tiefe": "30,5"}
    mounted = ", ".join(
        f"{depth_label if label == 'Tiefe' else label}: {lengths[label]} cm" for label in order
    )
    page = _page().replace("Breite: 60 cm, Länge: 120 cm, Höhe: 75 cm", mounted)
    result = extract_jysk_candidate(page, url=URL, variant_id="3650044", observed_at=WHEN)
    assert result.dimensions.width.value == "56"
    assert result.dimensions.depth.value == "30.5"
    assert result.dimensions.height.value == "23"
    assert json.loads(result.dimensions.evidence.excerpt)["mounted"] == mounted
    assert result.approval is None


@pytest.mark.parametrize(
    "mounted",
    [
        "Breite: 56 cm, Höhe: 23 cm",
        "Breite: 56 cm, Höhe: 23 cm, Höhe: 30 cm",
        "Breite: 56 cm, Länge: 30 cm, Tiefe: 30 cm",
        "Breite: 56 cm, Höhe: 23 cm, Tiefe: unknown",
        "Breite: 56 cm, Höhe: 23 cm, Tiefe: 30 inches",
    ],
)
def test_incomplete_or_ambiguous_mounted_axes_remain_missing(mounted: str) -> None:
    page = _page().replace("Breite: 60 cm, Länge: 120 cm, Höhe: 75 cm", mounted)
    result = extract_jysk_candidate(page, url=URL, variant_id="3650044", observed_at=WHEN)
    assert result.dimensions is None


@pytest.mark.parametrize("change", ["sku", "sibling", "duplicate"])
def test_exact_variant_and_offer_are_required(change: str) -> None:
    with pytest.raises(ValueError):
        extract_jysk_candidate(
            _page(sibling=change == "sibling", duplicate=change == "duplicate"),
            url=URL,
            variant_id="3650045" if change == "sku" else "3650044",
            observed_at=WHEN,
        )


def test_unassembled_size_and_unspecified_weight_remain_review_notes() -> None:
    page = (
        _page()
        + """<table>
    <tr><th>Größe unmontiert</th><td>Breite: 65 cm, Länge: 128 cm, Höhe: 8 cm</td></tr>
    <tr><th>Gewicht</th><td>18 kg</td></tr>
    <tr><th>Anzahl der Pakete</th><td>1</td></tr>
    </table>"""
    )
    result = extract_jysk_candidate(page, url=URL, variant_id="3650044", observed_at=WHEN)
    assert len(result.use_evidence) == 3
    assert "18 kg" in " ".join(e.excerpt for e in result.use_evidence)
    assert result.fulfilment is None and result.approval is None
    assert result.dimensions.height.value == "75"


@pytest.mark.parametrize("category", ["side_table", "coffee_table"])
def test_explicit_assembled_diameter_bounds_a_table_footprint(category: str) -> None:
    page = _page().replace(
        "Breite: 60 cm, Länge: 120 cm, Höhe: 75 cm", "Durchmesser: 47,5 cm, Höhe: 51 cm"
    )
    result = extract_jysk_candidate(
        page, url=URL, variant_id="3650044", observed_at=WHEN, category=category
    )
    assert result.dimensions.width.value == result.dimensions.depth.value == "47.5"
    assert result.dimensions.height.value == "51"
    assert "square" in result.dimensions.evidence.excerpt
    assert result.approval is None


@pytest.mark.parametrize("category", [None, "chair", "desk"])
def test_diameter_does_not_define_an_unrelated_furniture_category(category: str | None) -> None:
    page = _page().replace(
        "Breite: 60 cm, Länge: 120 cm, Höhe: 75 cm", "Durchmesser: 47 cm, Höhe: 51 cm"
    )
    result = extract_jysk_candidate(
        page, url=URL, variant_id="3650044", observed_at=WHEN, category=category
    )
    assert result.dimensions is None
