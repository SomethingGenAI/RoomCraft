"""Reproducible proposed-theme coverage using current eligible complete purchases."""

from __future__ import annotations

from dataclasses import dataclass

from roomcraft_schema.catalogue import CatalogueFile, CatalogueValidation
from roomcraft_schema.media import CatalogueMedia
from roomcraft_schema.themes import CatalogueThemeHints

from .catalogue import catalogue_snapshot_id
from .catalogue_media import CatalogueMediaIndex

FUNCTION_BY_CATEGORY = {
    "bed": "sleeping",
    "desk": "working",
    "chair": "seating",
    "armchair": "seating",
    "sofa": "seating",
    "stool": "seating",
    "bench": "seating",
    "pouf": "seating",
    "footstool": "seating",
    "shoe_rack": "storage",
    "shoe_storage_bench": "storage",
    "open_storage_table": "storage",
    "clothes_rail": "storage",
    "coat_rack": "storage",
    "storage_trolley": "storage",
    "wardrobe": "storage",
    "shelf": "storage",
    "dresser": "storage",
    "coffee_table": "tables",
    "side_table": "tables",
    "floor_lamp": "lighting",
}


@dataclass(frozen=True)
class ThemeCoverageCell:
    product_ids: tuple[str, ...]
    family_ids: tuple[str, ...]
    minimum_merchandise_cents: int | None
    maximum_merchandise_cents: int | None


def check_theme_bindings(catalogue: CatalogueFile, hints: CatalogueThemeHints) -> None:
    """Reject stale image assessments; neither this nor the hints approve style quality."""
    hints = CatalogueThemeHints.model_validate(hints.model_dump())
    if hints.catalogue_snapshot != catalogue_snapshot_id(catalogue):
        raise ValueError("theme hints refer to another catalogue snapshot")
    products = {product.id: product for product in catalogue.products}
    for proposal in hints.products:
        product = products.get(proposal.product_id)
        if product is None or product.image_sha256 != proposal.image_hash:
            raise ValueError("theme proposal does not match an exact current product image")


def summarise_theme_coverage(
    catalogue: CatalogueFile,
    validation: CatalogueValidation,
    media: CatalogueMedia,
    hints: CatalogueThemeHints,
    *,
    core_only: bool = False,
) -> dict[str, dict[str, ThemeCoverageCell]]:
    """Count families and complete purchase prices; no fit or human-rating claim."""
    check_theme_bindings(catalogue, hints)
    if validation.snapshot_id != catalogue_snapshot_id(catalogue):
        raise ValueError("theme coverage eligibility refers to another catalogue snapshot")
    media_index = CatalogueMediaIndex(catalogue, media)
    products = {product.id: product for product in catalogue.products}
    eligible = {
        assessment.product_id: assessment.snapshot
        for assessment in validation.assessments
        if assessment.eligible
    }
    functions = tuple(dict.fromkeys(FUNCTION_BY_CATEGORY.values()))
    groups: dict[str, dict[str, list[str]]] = {
        theme.id: {function: [] for function in functions} for theme in hints.themes
    }
    for proposal in hints.products:
        if proposal.product_id not in eligible:
            continue
        product = products[proposal.product_id]
        function = FUNCTION_BY_CATEGORY.get(product.category)
        if function is None:
            raise ValueError("theme coverage needs an explicit functional-category mapping")
        for assignment in proposal.assignments:
            if not core_only or assignment.role == "core":
                groups[assignment.theme][function].append(product.id)
    result = {}
    for theme, cells in groups.items():
        result[theme] = {}
        for function, ids in cells.items():
            families = set()
            for product_id in ids:
                record = media_index.get(product_id)
                if record is None:
                    raise ValueError("theme family coverage needs a source-bound media record")
                families.add(record.family_id)
            prices = [eligible[product_id].price_cents for product_id in ids]
            result[theme][function] = ThemeCoverageCell(
                product_ids=tuple(sorted(ids)),
                family_ids=tuple(sorted(families)),
                minimum_merchandise_cents=min(prices) if prices else None,
                maximum_merchandise_cents=max(prices) if prices else None,
            )
    return result
