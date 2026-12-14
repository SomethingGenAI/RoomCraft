"""Compatibility imports plus the private model-response shape for wish extraction."""

from pydantic import Field, field_validator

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
