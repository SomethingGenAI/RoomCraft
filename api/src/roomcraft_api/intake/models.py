"""Wish intake shapes. Local to the API until the shared schema (ROO-16) covers wishes.

There is deliberately no budget, price or dimension field anywhere here: the budget comes only
from the user's explicit budget input, and measurements only from the room editor.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

# Categories and styles match the Ideas page options (PR #13), in lower case.
Category = Literal["bed", "desk", "chair", "wardrobe", "shelving", "sofa", "lighting"]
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

MAX_REPLY_CHARS = 400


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

    @field_validator("must_have", mode="before")
    @classmethod
    def _category_labels(cls, value: object) -> object:
        """Accept the Ideas page labels ("Bed", "Shelving")."""
        if isinstance(value, list):
            return [_label_to_id(item) if isinstance(item, str) else item for item in value]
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


class WishExtraction(WishProfile):
    """Structured wish profile plus a short reply to the user."""

    # The JSON schema sent to Gemini is generated from this class, docstring included.

    reply: str = Field(description="One or two friendly sentences acknowledging the wishes.")
    follow_up_question: str | None = Field(
        default=None, description="One short question if something important is unclear."
    )

    # Length is checked here rather than in the schema: Gemini's schema subset has no maxLength.
    @field_validator("reply", "follow_up_question")
    @classmethod
    def _short(cls, value: str | None) -> str | None:
        if value is not None and len(value) > MAX_REPLY_CHARS:
            raise ValueError("text too long")
        return value


class CatalogueTerms(BaseModel):
    """Wish profile in catalogue vocabulary, mapped by code (see catalogue_terms.py)."""

    categories: list[str]
    unsupported_categories: list[Category]  # wanted, but no catalogue product of that type
    disliked_attribute_tags: list[str]


class IntakeResponse(BaseModel):
    reply: str
    follow_up_question: str | None
    profile: WishProfile
    catalogue: CatalogueTerms
    prompt_version: str
