"""Embedding provenance and ranking output, separate from fit/budget acceptance."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import AwareDatetime, Field, StrictFloat, StrictInt, model_validator

from .common import Cents, Id, StrictModel

ContentHash = Annotated[str, Field(pattern=r"^sha256:[0-9a-f]{64}$")]
FiniteFloat = Annotated[StrictFloat, Field(allow_inf_nan=False)]


class EmbeddingSpace(StrictModel):
    """Exact provider/model revision and preprocessing recipe shared by image/text vectors.

    The producer must confirm multimodal compatibility before using a real model.
    Merely constructing this metadata is not evidence of provider access or quality.
    """

    provider: Literal["google"]
    model: str = Field(min_length=1, max_length=200)
    model_revision: str = Field(min_length=1, max_length=200)
    dimensions: Annotated[StrictInt, Field(ge=1, le=8192)]
    recipe_id: Id


class EmbeddingVector(StrictModel):
    space: EmbeddingSpace
    input_kind: Literal["image", "text", "style_mix"]
    source_hash: ContentHash
    values: list[FiniteFloat] = Field(min_length=1, max_length=8192)
    created_at: AwareDatetime

    @model_validator(mode="after")
    def _valid_vector(self) -> EmbeddingVector:
        if len(self.values) != self.space.dimensions:
            raise ValueError("vector length must match its declared embedding space")
        if not any(self.values):
            raise ValueError("zero vectors have no cosine direction")
        return self


class RankedProduct(StrictModel):
    product_id: Id
    cosine_similarity: Annotated[FiniteFloat, Field(ge=-1, le=1)]
    unit_price_cents: Cents


class RankingResult(StrictModel):
    catalogue_snapshot: ContentHash
    space: EmbeddingSpace
    hits: list[RankedProduct]
    excluded: dict[
        Id,
        Literal[
            "INELIGIBLE",
            "MISSING_IMAGE_HASH",
            "MISSING_EMBEDDING",
            "STALE_IMAGE",
            "WRONG_SPACE",
            "WRONG_INPUT_KIND",
            "CATEGORY_FILTER",
            "PRICE_FILTER",
            "USER_EXCLUDED",
        ],
    ]
