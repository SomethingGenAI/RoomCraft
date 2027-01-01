"""Embedding provenance and ranking output, separate from fit/budget acceptance."""

from __future__ import annotations

import hashlib
import json
from typing import Annotated, Literal

from pydantic import (
    AwareDatetime,
    Field,
    SerializerFunctionWrapHandler,
    StrictFloat,
    StrictInt,
    model_serializer,
    model_validator,
)

from .common import Cents, Id, StrictModel

ContentHash = Annotated[str, Field(pattern=r"^sha256:[0-9a-f]{64}$")]
FiniteFloat = Annotated[StrictFloat, Field(allow_inf_nan=False)]


class EmbeddingSpace(StrictModel):
    """Exact provider/model revision and preprocessing recipe shared by image/text vectors.

    The producer must confirm multimodal compatibility before using a real model.
    Merely constructing this metadata is not evidence of provider access or quality.
    """

    provider: Literal["google", "bedrock"]
    model: str = Field(min_length=1, max_length=200)
    model_revision: str = Field(min_length=1, max_length=200)
    dimensions: Annotated[StrictInt, Field(ge=1, le=8192)]
    recipe_id: Id


class ProductEmbeddingInput(StrictModel):
    """Actual bounded document text and image identity, preserved with the vector."""

    image_hash: ContentHash
    descriptor_hash: ContentHash
    descriptor_text: str = Field(min_length=1, max_length=4096)

    @model_validator(mode="after")
    def _descriptor_hash(self) -> ProductEmbeddingInput:
        raw = self.descriptor_text.encode("utf-8")
        if len(raw) > 4096:
            raise ValueError("product descriptor exceeds its UTF-8 byte bound")
        if self.descriptor_hash != "sha256:" + hashlib.sha256(raw).hexdigest():
            raise ValueError("descriptor hash must match the actual embedded text")
        return self

    @property
    def source_hash(self) -> str:
        raw = json.dumps(
            {"image_hash": self.image_hash, "descriptor_hash": self.descriptor_hash},
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
        return "sha256:" + hashlib.sha256(raw).hexdigest()


class EmbeddingVector(StrictModel):
    space: EmbeddingSpace
    input_kind: Literal["image", "image_text", "text", "style_mix"]
    source_hash: ContentHash
    product_input: ProductEmbeddingInput | None = None
    values: list[FiniteFloat] = Field(min_length=1, max_length=8192)
    created_at: AwareDatetime

    @model_validator(mode="after")
    def _valid_vector(self) -> EmbeddingVector:
        if self.input_kind == "image_text":
            if self.product_input is None or self.source_hash != self.product_input.source_hash:
                raise ValueError("image_text vectors require matching combined input provenance")
        elif self.product_input is not None:
            raise ValueError("product input provenance belongs only to image_text vectors")
        if len(self.values) != self.space.dimensions:
            raise ValueError("vector length must match its declared embedding space")
        if not any(self.values):
            raise ValueError("zero vectors have no cosine direction")
        return self

    @model_serializer(mode="wrap")
    def _preserve_legacy_bytes(self, handler: SerializerFunctionWrapHandler) -> dict:
        result = handler(self)
        if self.product_input is None:
            result.pop("product_input", None)
        return result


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
            "STALE_DESCRIPTOR",
            "WRONG_SPACE",
            "WRONG_INPUT_KIND",
            "CATEGORY_FILTER",
            "PRICE_FILTER",
            "USER_EXCLUDED",
        ],
    ]
