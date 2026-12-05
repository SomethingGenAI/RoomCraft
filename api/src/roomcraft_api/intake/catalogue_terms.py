"""Translate intake words into catalogue IDs. Code decides this mapping, not the model.

The Ideas page (PR #13) offers seven furniture types and the intake extracts broad look words.
The catalogue (PR #29 stack, not yet on main) uses its own category IDs and sourced attribute
tags such as ``colour_black``. These tables connect the two so a wish profile can feed a
``CatalogueRecommendationRequest`` (``categories``, ``disliked_attribute_tags``).

Style words such as "cosy" or "scandinavian" are not mapped to tags: they rank products via the
style embedding and never remove a product.
"""

from collections.abc import Collection, Iterable

from roomcraft_schema.catalogue import CatalogueFile

from ..config import REPO_ROOT, Settings, get_settings
from .models import CatalogueTerms, Category, StyleTag, WishProfile

# Catalogue categories that serve each Ideas page furniture type, closest match first.
# "Lighting" currently offers floor lamps. A rail is an alternative, not a wardrobe.
CATEGORY_TO_CATALOGUE: dict[Category, tuple[str, ...]] = {
    "bed": ("bed",),
    "desk": ("desk",),
    "chair": ("chair",),
    "sofa": ("sofa",),
    "wardrobe": ("wardrobe",),
    "shelving": ("shelf",),
    "lighting": ("floor_lamp",),
}

CATEGORY_ALTERNATIVES: dict[Category, tuple[str, ...]] = {"wardrobe": ("clothes_rail",)}

# Sourced catalogue attribute tags to exclude when the user dislikes a look. Only looks with a
# clear tag equivalent are listed; the others stay ranking-only.
DISLIKE_TO_ATTRIBUTE_TAGS: dict[StyleTag, tuple[str, ...]] = {
    "dark_colours": ("colour_black", "colour_black_brown", "colour_dark_brown", "colour_dark_grey"),
    "light_colours": ("colour_white", "colour_ivory", "colour_beige", "colour_light_beige"),
    "warm_wood": (
        "appearance_oak_effect",
        "appearance_walnut_effect",
        "material_oak",
        "material_pine",
        "material_acacia",
        "surface_walnut_veneer",
    ),
    "natural_materials": (
        "material_oak",
        "material_pine",
        "material_birch",
        "material_bamboo",
        "material_acacia",
        "surface_birch_veneer",
        "surface_walnut_veneer",
    ),
    "colourful": ("colour_green", "colour_yellow", "colour_red"),
}


def read_catalogue_categories(settings: Settings | None = None) -> frozenset[str]:
    """Current source vocabulary; this is not a stock or solver-eligibility assertion."""
    config = settings or get_settings()
    path = config.catalogue_path
    if not path.is_absolute():
        path = REPO_ROOT / path
    catalogue = CatalogueFile.model_validate_json(path.read_bytes())
    return frozenset(product.category for product in catalogue.products)


def _ordered[T](values: Iterable[T]) -> list[T]:
    """Drop repeats, keeping the first occurrence."""
    return list(dict.fromkeys(values))


def catalogue_terms(
    profile: WishProfile, available: Collection[str] | None = None
) -> CatalogueTerms:
    """Catalogue search terms for the wanted furniture and disliked looks in a profile.

    A wanted type is unsupported when none of its catalogue categories has a product, so the UI
    can say so instead of silently showing nothing.
    """
    if available is None:
        available = read_catalogue_categories()
    categories: list[str] = []
    unsupported: list[Category] = []
    alternatives: dict[Category, list[str]] = {}
    for wanted in _ordered([*profile.must_haves, *profile.nice_to_haves]):
        matches = [c for c in CATEGORY_TO_CATALOGUE[wanted] if c in available]
        categories += matches
        if not matches:
            unsupported.append(wanted)
            options = [c for c in CATEGORY_ALTERNATIVES.get(wanted, ()) if c in available]
            if options:
                alternatives[wanted] = options
    tags = [tag for look in profile.dislikes for tag in DISLIKE_TO_ATTRIBUTE_TAGS.get(look, ())]
    return CatalogueTerms(
        categories=_ordered(categories),
        unsupported_categories=unsupported,
        disliked_attribute_tags=_ordered(tags),
        alternative_categories=alternatives,
    )
