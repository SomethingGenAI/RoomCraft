"""Translate intake words into catalogue IDs. Code decides this mapping, not the model.

The Ideas page (PR #13) offers seven furniture types and the intake extracts broad look words.
The catalogue (PR #29 stack, not yet on main) uses its own category IDs and sourced attribute
tags such as ``colour_black``. These tables connect the two so a wish profile can feed a
``CatalogueRecommendationRequest`` (``categories``, ``disliked_attribute_tags``).

Style words such as "cosy" or "scandinavian" are not mapped to tags: they rank products via the
style embedding and never remove a product.
"""

from collections.abc import Collection, Iterable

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

# Stand-in until the catalogue is on main: categories with at least one product in
# data/catalogue/expanded-beta-catalogue.json on PR #29 (c4943fe). Afterwards pass the live
# snapshot's ``available_categories`` instead.
KNOWN_CATALOGUE_CATEGORIES: frozenset[str] = frozenset(
    {
        "armchair",
        "bed",
        "bench",
        "chair",
        "clothes_rail",
        "coat_rack",
        "coffee_table",
        "desk",
        "floor_lamp",
        "footstool",
        "open_storage_table",
        "pouf",
        "shoe_rack",
        "shoe_storage_bench",
        "side_table",
        "sofa",
        "stool",
        "storage_trolley",
    }
)


def _ordered[T](values: Iterable[T]) -> list[T]:
    """Drop repeats, keeping the first occurrence."""
    return list(dict.fromkeys(values))


def catalogue_terms(
    profile: WishProfile, available: Collection[str] = KNOWN_CATALOGUE_CATEGORIES
) -> CatalogueTerms:
    """Catalogue search terms for the wanted furniture and disliked looks in a profile.

    A wanted type is unsupported when none of its catalogue categories has a product, so the UI
    can say so instead of silently showing nothing.
    """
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
