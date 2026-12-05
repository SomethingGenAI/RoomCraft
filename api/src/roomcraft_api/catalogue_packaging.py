"""Read IKEA's explicit packaging section after the caller verifies the exact offer variant.

Package cards describe one component unit; the component header supplies its multiplicity.
The declared product-wide package count must reconcile, including every component and card.
This produces source observations, never catalogue approval or a usable-product conclusion.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from fractions import Fraction
from html.parser import HTMLParser

from roomcraft_schema.catalogue import (
    DimensionsEvidence,
    Evidence,
    FulfilmentEvidence,
    PackageEvidence,
    SourceLength,
    SourceMass,
)

EvidenceFactory = Callable[[str, object], Evidence]
PREFIX = "pipf-measurements-tab__"


@dataclass
class _Node:
    tag: str
    attrs: dict[str, str | None]
    children: list[_Node | str] = field(default_factory=list)

    def text(self) -> str:
        if self.tag in {"script", "style"}:
            return ""
        return " ".join(
            (child if isinstance(child, str) else child.text()) for child in self.children
        ).strip()

    def find(self, class_name: str) -> list[_Node]:
        return [n for n in self.walk() if class_name in (n.attrs.get("class") or "").split()]

    def walk(self) -> Iterator[_Node]:
        if self.tag in {"script", "style"}:
            return
        yield self
        for child in self.children:
            if isinstance(child, _Node):
                yield from child.walk()


class _PackagingSection(HTMLParser):
    """A bounded tree for this section only; no page scripts, links or reviews are consumed."""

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
        self.root: _Node | None = None
        self.stack: list[_Node] = []
        self.nodes = self.characters = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        node = _Node(tag, dict(attrs))
        if node.attrs.get("id") == "SEC_measurements-packaging":
            if self.root is not None:
                raise ValueError("duplicate packaging section")
            self.root = node
        elif self.stack:
            self.stack[-1].children.append(node)
        else:
            return
        self.nodes += 1
        if self.nodes > 10000 or len(self.stack) >= 32:
            raise ValueError("packaging section exceeds parser limits")
        if tag not in self.void:
            self.stack.append(node)

    def handle_endtag(self, tag: str) -> None:
        if self.stack and tag not in self.void:
            if self.stack[-1].tag != tag:
                raise ValueError("malformed packaging section")
            self.stack.pop()

    def handle_data(self, data: str) -> None:
        if self.stack:
            self.characters += len(data)
            if self.characters > 200000:
                raise ValueError("packaging section exceeds text limit")
            self.stack[-1].children.append(data)


def extract_ikea_packaging(
    page: str, *, variant_id: str, combination: bool, evidence: EvidenceFactory
) -> FulfilmentEvidence | None:
    """Retain exact source quantities/units; an absent section means unknown packaging.

    A present but inconsistent/unsupported section fails extraction instead of silently
    dropping a parcel. The caller has already matched Product/Offer to the supplied variant.
    """
    if len(page) > 10_000_000:
        raise ValueError("source page exceeds the parser resource limit")
    parser = _PackagingSection()
    parser.feed(page)
    parser.close()
    if parser.stack:
        raise ValueError("unclosed packaging section")
    root = parser.root
    if root is None:
        return None
    groups = root.find(PREFIX + "package")
    if not groups or len(groups) > 100:
        raise ValueError("packaging section has no supported component groups")
    declarations = root.find(PREFIX + "package-count")
    total = None
    if declarations:
        if len(declarations) != 1:
            raise ValueError("ambiguous package-count declarations")
        match = re.fullmatch(
            r"Dieses Produkt besteht aus ([1-9][0-9]*) Paketen",
            " ".join(declarations[0].text().split()),
        )
        if match is None:
            raise ValueError("unsupported package-count declaration")
        total = int(match[1])
    packages: list[PackageEvidence] = []
    component_ids: list[str] = []
    for group in groups:
        headings = group.find(PREFIX + "package-name")
        identifiers = group.find("pipf-product-identifier__value")
        if len(headings) != 1 or len(identifiers) != 1:
            raise ValueError("package group must identify one exact component and quantity")
        header = " ".join(headings[0].text().split())
        quantity_match = re.fullmatch(r"([1-9][0-9]*) × .+", header)
        component = identifiers[0].text().strip()
        if (
            quantity_match is None
            or re.fullmatch(r"[0-9]{3}[.][0-9]{3}[.][0-9]{2}", component) is None
        ):
            raise ValueError("unsupported component identity or quantity")
        quantity = int(quantity_match[1])
        if quantity > 100 or component in component_ids:
            raise ValueError("duplicate component group or excessive quantity")
        component_ids.append(component)
        cards = group.find(PREFIX + "package-measurement-card")
        if not cards or len(cards) > 100:
            raise ValueError("package group has no supported cards")
        for index, card in enumerate(cards, start=1):
            numbers = card.find(PREFIX + "package-heading")
            if len(cards) > 1:
                if len(numbers) != 1 or numbers[0].text().strip() != f"Paket {index}":
                    raise ValueError("package cards must form the complete numbered sequence")
            elif numbers and (len(numbers) != 1 or numbers[0].text().strip() != "Paket 1"):
                raise ValueError("a single package card cannot start after package 1")
            rows = card.find(PREFIX + "package-measurement-item")
            values: dict[str, str] = {}
            for row in rows:
                labels = row.find(PREFIX + "package-measurement-label")
                if len(labels) != 1:
                    raise ValueError("package row needs exactly one label")
                label = labels[0].text().strip().rstrip(":")
                # The source value is all row text outside the label subtree.
                value = " ".join(
                    c if isinstance(c, str) else c.text()
                    for c in row.children
                    if c is not labels[0]
                ).strip()
                if label in values:
                    raise ValueError("duplicate package measurement")
                values[label] = value
            weight_label = "Gewicht" if "Gewicht" in values else "Gewicht bis zu"
            if set(values) == {"Breite", "Länge", "Höhe", weight_label}:
                width, depth, height = (values[key] for key in ("Breite", "Länge", "Höhe"))
                cylindrical = False
            elif set(values) == {"Länge", "Durchmesser", weight_label}:
                # A cylinder fits inside D × L × D. Keep the raw shape and derivation;
                # these dimensions are conservative transport bounds, not an actual carton.
                width = height = values["Durchmesser"]
                depth = values["Länge"]
                cylindrical = True
            else:
                raise ValueError("missing or unsupported package measurement")
            facts = {
                "component_article_number": component,
                "component_quantity": quantity,
                "package_index": index,
                "component_package_cards": len(cards),
                "declared_total_packages": total,
                "measurements": values,
            }
            locator = f"#SEC_measurements-packaging / {component} / Paket {index}"
            if cylindrical:
                facts.update(
                    shape="cylinder",
                    dimensions_interpretation="conservative_enclosing_box",
                    dimension_mapping={
                        "width": "Durchmesser",
                        "depth": "Länge",
                        "height": "Durchmesser",
                    },
                )
                locator += " / cylinder enclosing box, not actual carton dimensions"
            source = evidence(locator, facts)
            packages.append(
                PackageEvidence(
                    dimensions=DimensionsEvidence(
                        width=_length(width),
                        depth=_length(depth),
                        height=_length(height),
                        kind="packaging",
                        evidence=source,
                    ),
                    weight=_mass(values[weight_label]),
                    quantity=quantity,
                    evidence=source,
                )
            )
    count = sum(p.quantity for p in packages)
    expected = f"{variant_id[:3]}.{variant_id[3:6]}.{variant_id[6:]}"
    if not combination and component_ids != [expected]:
        raise ValueError("ordinary product packaging must match its exact article number")
    if total is None:
        if count != 1 or component_ids != [expected]:
            raise ValueError("multiple/component packages require a reconciled product-wide total")
    elif count != total:
        raise ValueError("package card quantities disagree with the declared total")
    return FulfilmentEvidence(packages=packages, packages_complete=True)


def _length(value: str) -> SourceLength:
    match = re.fullmatch(r"([0-9]+(?:[.,][0-9]+)?)\s*(mm|cm|m)", value)
    if match is None or Fraction(match[1].replace(",", ".")) <= 0:
        raise ValueError("invalid package length")
    return SourceLength(value=match[1].replace(",", "."), unit=match[2])


def _mass(value: str) -> SourceMass:
    match = re.fullmatch(r"([0-9]+(?:[.,][0-9]+)?)\s*(g|kg)", value)
    if match is None or Fraction(match[1].replace(",", ".")) <= 0:
        raise ValueError("invalid package mass")
    return SourceMass(value=match[1].replace(",", "."), unit=match[2])
