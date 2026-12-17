"""Shared intake API contracts; budget and measured geometry stay outside model input."""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

# Canonical profile vocabulary; the Ideas page uses two different request IDs.
type Category = Literal[
    "bed",
    "desk",
    "chair",
    "wardrobe",
    "shelving",
    "sofa",
    "lighting",
    "chest_of_drawers",
    "cabinet",
    "side_table",
    "coffee_table",
    "armchair",
    "clothes_rail",
]
IdeasCategory = Category | Literal["shelf", "lamp"]
_IDEAS_CATEGORY_ALIASES = {"shelf": "shelving", "lamp": "lighting"}
Style = Literal["scandinavian", "minimal", "industrial", "cosy", "no_preference"]
StyleTag = Literal[
    "scandinavian",
    "minimal",
    "industrial",
    "cosy",
    "warm_wood",
    "light_colours",
    "dark_colours",
    "natural_materials",
    "plants",
    "colourful",
    "modern",
    "vintage",
]
RoomUse = Literal["sleep", "study", "work_from_home", "guests", "relax", "hobby", "storage"]
Priority = Literal["low_price", "storage", "floor_space", "comfort", "workspace", "calm"]

WishText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]


def _label_to_id(label: str) -> str:
    """Ideas page label to ID, e.g. "No preference" -> "no_preference". Unknown IDs still fail."""
    return "_".join(label.strip().lower().split())


class IntakeRequest(BaseModel):
    """One intake turn: all wishes so far plus the current Ideas selections."""

    model_config = ConfigDict(extra="forbid")  # e.g. a smuggled "budget" field is rejected

    wishes: list[WishText] = Field(min_length=1, max_length=20)  # Ideas page MAX_WISHES
    style: Style | None = None
    must_have: list[Category] = Field(default_factory=list, max_length=7)

    @field_validator("style", mode="before")
    @classmethod
    def _style_label(cls, value: object) -> object:
        """Accept the Ideas page label ("No preference"); its empty string means not chosen."""
        if isinstance(value, str):
            return _label_to_id(value) or None
        return value

    @field_validator(
        "must_have",
        mode="before",
        json_schema_input_type=Annotated[list[IdeasCategory], Field(max_length=7)],
    )
    @classmethod
    def _category_labels(cls, value: object) -> object:
        """Accept current Ideas IDs and legacy labels; profiles use canonical categories."""
        if isinstance(value, list) and len(value) <= 7:
            normalized = [_label_to_id(item) if isinstance(item, str) else item for item in value]
            canonical = [
                _IDEAS_CATEGORY_ALIASES.get(item, item) if isinstance(item, str) else item
                for item in normalized
            ]
            # Keep the raw seven-selection cap; aliases cannot shrink an oversized input
            # into an accepted request. Non-strings still reach normal field validation.
            return (
                list(dict.fromkeys(canonical))
                if all(isinstance(i, str) for i in canonical)
                else canonical
            )
        return value


class WishProfile(BaseModel):
    """Typed requirements extracted from free text. Suggestions for the UI, not hard constraints."""

    room_use: list[RoomUse] = Field(default_factory=list, max_length=7)
    style_tags: list[StyleTag] = Field(default_factory=list, max_length=6)
    dislikes: list[StyleTag] = Field(default_factory=list, max_length=6)
    must_haves: list[Category] = Field(default_factory=list, max_length=7)
    nice_to_haves: list[Category] = Field(default_factory=list, max_length=7)
    owned_items: list[Category] = Field(default_factory=list, max_length=7)
    priorities: list[Priority] = Field(default_factory=list, max_length=6)


class CatalogueTerms(BaseModel):
    """Wish profile in catalogue vocabulary, mapped by code (see catalogue_terms.py)."""

    categories: list[str]
    unsupported_categories: list[Category]  # wanted, but no catalogue product of that type
    disliked_attribute_tags: list[str]
    alternative_categories: dict[Category, list[str]] = Field(default_factory=dict)


class IntakeResponse(BaseModel):
    reply: str
    follow_up_question: str | None
    profile: WishProfile
    catalogue: CatalogueTerms
    prompt_version: str
