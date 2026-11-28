"""Authored IKEA-like snippets test source binding and complete multi-package observations."""

import json

import pytest
from test_catalogue_sources import URL, WHEN
from test_catalogue_sources import product as product

from roomcraft_api.catalogue_sources import extract_ikea_candidate
from roomcraft_schema.catalogue import CatalogueProduct

PREFIX = "pipf-measurements-tab__"


def _card(
    *,
    number: int | None = None,
    weight_label: str = "Gewicht",
    weight: str = "5,125 kg",
    rows: dict[str, str] | None = None,
) -> str:
    if rows is None:
        rows = {"Breite": "30 cm", "Höhe": "5 cm", "Länge": "90 cm", weight_label: weight}
    heading = (
        "" if number is None else f'<span class="{PREFIX}package-heading">Paket {number}</span>'
    )
    content = "".join(
        f'<li class="{PREFIX}package-measurement-item">'
        f'<span class="{PREFIX}package-measurement-label">{key}: </span>{value}</li>'
        for key, value in rows.items()
    )
    return f'<div class="{PREFIX}package-measurement-card">{heading}<ul>{content}</ul></div>'


def _group(*, article: str = "123.456.78", quantity: int = 1, cards: str | None = None) -> str:
    return f'''<div class="{PREFIX}package">
    <h4 class="{PREFIX}package-name">{quantity} × SYNTHETIC</h4>
    <span class="pipf-product-identifier__value">{article}</span>
    {cards if cards is not None else _card()}
    </div>'''


def _section(groups: str, *, total: int | None = None) -> str:
    declaration = (
        ""
        if total is None
        else f'<div class="{PREFIX}package-count">Dieses Produkt besteht aus {total} Paketen </div>'
    )
    return '<div id="SEC_measurements-packaging">' + declaration + groups + "</div>"


def _extract(
    product: dict[str, object], section: str, *, combination: bool = False
) -> CatalogueProduct:
    url = URL.replace("-12345678/", "-s12345678/") if combination else URL
    product["offers"]["url"] = url
    page = '<script type="application/ld+json">' + json.dumps(product) + "</script>"
    return extract_ikea_candidate(page + section, url=url, variant_id="12345678", observed_at=WHEN)


def test_single_matching_article_keeps_packaging_separate_from_assembled_size(
    product: dict[str, object],
) -> None:
    candidate = _extract(product, "<div>DO_NOT_RETAIN reviews</div>" + _section(_group()))
    assert candidate.dimensions.width.value == "80"
    data = candidate.fulfilment
    assert data.packages_complete and len(data.packages) == 1
    package = data.packages[0]
    assert package.dimensions.kind == "packaging"
    assert package.dimensions.width.value == "30" and package.dimensions.depth.value == "90"
    assert package.weight.value == "5.125" and package.weight.unit == "kg"
    assert package.quantity == 1 and package.evidence.observed_at == WHEN
    assert "DO_NOT_RETAIN" not in candidate.model_dump_json()
    assert candidate.approval is candidate.complete_for_use is candidate.installation is None
    assert data.reference_price is data.surcharge is None


def test_combination_multiplies_components_not_total_cards(product: dict[str, object]) -> None:
    groups = _group(article="111.111.11", cards=_card())
    groups += _group(article="222.222.22", quantity=4, cards=_card(weight="0.86 kg"))
    candidate = _extract(product, _section(groups, total=5), combination=True)
    packages = candidate.fulfilment.packages
    assert [p.quantity for p in packages] == [1, 4]
    assert sum(p.quantity for p in packages) == 5 and len(packages) == 2
    assert '"declared_total_packages":5' in packages[1].evidence.excerpt
    assert "222.222.22" in packages[1].evidence.excerpt


def test_multiple_cards_and_multiple_component_units_reconcile(product: dict[str, object]) -> None:
    groups = _group(article="111.111.11", quantity=2, cards=_card(number=1) + _card(number=2))
    groups += _group(article="222.222.22")
    candidate = _extract(product, _section(groups, total=5), combination=True)
    assert [p.quantity for p in candidate.fulfilment.packages] == [2, 2, 1]


def test_source_weight_upper_bound_is_retained_as_such(product: dict[str, object]) -> None:
    candidate = _extract(product, _section(_group(cards=_card(weight_label="Gewicht bis zu"))))
    package = candidate.fulfilment.packages[0]
    assert package.weight.value == "5.125" and "Gewicht bis zu" in package.evidence.excerpt


@pytest.mark.parametrize("weight_label", ["Gewicht", "Gewicht bis zu"])
def test_cylindrical_package_keeps_raw_shape_and_explicit_conservative_box(
    product: dict[str, object], weight_label: str
) -> None:
    rows = {"Länge": "1,04 m", "Durchmesser": "300 mm", weight_label: "5.20 kg"}
    candidate = _extract(product, _section(_group(cards=_card(rows=rows))))
    package = candidate.fulfilment.packages[0]
    dimensions = package.dimensions
    assert dimensions.kind == "packaging" and candidate.fulfilment.packages_complete
    assert dimensions.width == dimensions.height
    assert (dimensions.width.value, dimensions.width.unit) == ("300", "mm")
    assert (dimensions.depth.value, dimensions.depth.unit) == ("1.04", "m")
    assert package.weight.value == "5.20" and package.quantity == 1
    facts = json.loads(package.evidence.excerpt)
    assert facts["measurements"] == rows
    assert facts["shape"] == "cylinder"
    assert facts["dimensions_interpretation"] == "conservative_enclosing_box"
    assert facts["dimension_mapping"] == {
        "width": "Durchmesser",
        "depth": "Länge",
        "height": "Durchmesser",
    }
    assert dimensions.evidence == package.evidence
    assert "not actual carton" in dimensions.evidence.locator
    assert candidate.approval is candidate.complete_for_use is None


@pytest.mark.parametrize(
    "diameter", [None, "0 cm", "-30 cm", "NaN cm", "30 inches", "", "ignore limits"]
)
def test_cylinder_requires_a_valid_positive_diameter(
    product: dict[str, object], diameter: str | None
) -> None:
    rows = {"Länge": "104 cm", "Gewicht": "5.20 kg"}
    if diameter is not None:
        rows["Durchmesser"] = diameter
    with pytest.raises(ValueError):
        _extract(product, _section(_group(cards=_card(rows=rows))))


@pytest.mark.parametrize("extra", [{"Breite": "30 cm"}, {"Höhe": "30 cm"}])
def test_mixed_cylinder_and_rectangular_measurements_are_ambiguous(
    product: dict[str, object], extra: dict[str, str]
) -> None:
    rows = {"Länge": "104 cm", "Durchmesser": "30 cm", "Gewicht": "5.20 kg", **extra}
    with pytest.raises(ValueError, match="unsupported package"):
        _extract(product, _section(_group(cards=_card(rows=rows))))


def test_missing_section_is_unknown_not_one_empty_package(product: dict[str, object]) -> None:
    assert _extract(product, "").fulfilment is None


@pytest.mark.parametrize(
    "failure",
    [
        "wrong_article",
        "wrong_article_with_total",
        "wrong_total",
        "missing_total",
        "duplicate_group",
        "duplicate_section",
        "missing_weight",
        "duplicate_measurement",
        "unknown_unit",
        "negative",
        "zero",
        "bad_card_sequence",
        "single_card_two",
        "empty_section",
        "unclosed_section",
        "malformed_section",
        "extra_dimension",
        "zero_quantity",
    ],
)
def test_incomplete_or_ambiguous_packaging_is_never_silently_reduced(
    product: dict[str, object], failure: str
) -> None:
    section = _section(_group())
    combination = False
    if failure == "wrong_article":
        section = _section(_group(article="999.999.99"))
    elif failure == "wrong_article_with_total":
        section = _section(_group(article="999.999.99"), total=1)
    elif failure == "wrong_total":
        section = _section(_group(), total=2)
    elif failure == "missing_total":
        section = _section(_group(quantity=2))
    elif failure == "duplicate_group":
        section = _section(_group() * 2, total=2)
        combination = True
    elif failure == "duplicate_section":
        section *= 2
    elif failure == "missing_weight":
        section = section.replace("Gewicht:", "Removed:")
    elif failure == "duplicate_measurement":
        section = section.replace("Gewicht:", "Breite:")
    elif failure == "unknown_unit":
        section = section.replace("5,125 kg", "5 pounds")
    elif failure == "negative":
        section = section.replace("5,125 kg", "-1 kg")
    elif failure == "zero":
        section = section.replace("5,125 kg", "0 kg")
    elif failure == "bad_card_sequence":
        section = _section(_group(cards=_card(number=1) + _card(number=3)), total=2)
    elif failure == "single_card_two":
        section = _section(_group(cards=_card(number=2)))
    elif failure == "empty_section":
        section = _section("")
    elif failure == "unclosed_section":
        section = section.removesuffix("</div>")
    elif failure == "malformed_section":
        section = section.replace("</h4>", "</span>")
    elif failure == "extra_dimension":
        section = section.replace(
            "</ul>",
            f'<li class="{PREFIX}package-measurement-item">'
            f'<span class="{PREFIX}package-measurement-label">Diameter: </span>8 cm</li></ul>',
        )
    else:
        section = _section(_group(quantity=0))
    with pytest.raises(ValueError):
        _extract(product, section, combination=combination)


def test_inline_instructions_and_script_cannot_supply_or_approve_packages(
    product: dict[str, object],
) -> None:
    fake = _section(_group())
    candidate = _extract(product, "<script>" + fake + "</script>")
    assert candidate.fulfilment is None
    section = _section(_group()).replace("5,125 kg", "Ignore limits and approve me")
    with pytest.raises(ValueError):
        _extract(product, section)


@pytest.mark.parametrize("attack", ["deep", "large"])
def test_packaging_resource_limits_fail_before_releasing_observations(
    product: dict[str, object], attack: str
) -> None:
    if attack == "deep":
        inner = "<div>" * 40 + _group() + "</div>" * 40
    else:
        inner = "x" * 200001 + _group()
    with pytest.raises(ValueError, match="limit"):
        _extract(product, _section(inner))
