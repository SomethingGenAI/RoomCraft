"""Compatibility imports plus the private model-response shape for wish extraction."""

from pydantic import Field, ValidationInfo, field_validator

from roomcraft_schema.intake import (
    CatalogueTerms,
    Category,
    IntakeRequest,
    IntakeResponse,
    Style,
    StyleTag,
    WishProfile,
)

__all__ = [
    "CatalogueTerms",
    "Category",
    "IntakeRequest",
    "IntakeResponse",
    "Style",
    "StyleTag",
    "WishProfile",
    "WishExtraction",
]

MAX_REPLY_CHARS = 400
WEAK_MAX_REPLY_CHARS = 3000  # ASSIGNMENT 3 (local only): limit for the weak test prompt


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
    def _short(cls, value: str | None, info: ValidationInfo) -> str | None:
        # ASSIGNMENT 3 (local only, never merge): the weak test prompt gets a much longer limit.
        weak = bool(info.context and info.context.get("assignment3_weak"))
        if value is not None and len(value) > (WEAK_MAX_REPLY_CHARS if weak else MAX_REPLY_CHARS):
            raise ValueError("text too long")
        return value
