"""Catalogue retrieval and RAG context. None of these results is a verified room plan."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import AwareDatetime, Field, HttpUrl, StrictInt, model_validator

from .catalogue import BedAccessProfile
from .common import Cents, Id, PositiveCm, StrictModel
from .embeddings import ContentHash, EmbeddingSpace, EmbeddingVector, FiniteFloat
from .media import PhotoStatus, ProductMedia

CategoryQuery = Annotated[str, Field(min_length=1, max_length=40, pattern=r"^[a-z][a-z_ ]*$")]


class ProductFeedback(StrictModel):
    product_id: Id
    variant_id: str = Field(min_length=1, max_length=100)
    vote: Literal["like", "pass"]


class CatalogueRecommendationRequest(StrictModel):
    catalogue_snapshot: ContentHash
    preference_revision: Annotated[StrictInt, Field(ge=0)]
    query: EmbeddingVector
    categories: list[CategoryQuery] = Field(default_factory=list, max_length=20)
    limit: Annotated[StrictInt, Field(ge=1, le=20)] = 2
    feedback: list[ProductFeedback] = Field(default_factory=list, max_length=500)
    exclude_product_ids: list[Id] = Field(default_factory=list, max_length=500)
    disliked_attribute_tags: list[Id] = Field(default_factory=list, max_length=64)
    max_unit_price_cents: Cents | None = None

    @model_validator(mode="after")
    def _unique_preferences(self) -> CatalogueRecommendationRequest:
        ids = [feedback.product_id for feedback in self.feedback]
        if len(set(ids)) != len(ids):
            raise ValueError("feedback must contain one current vote per exact product")
        for values in (self.categories, self.exclude_product_ids, self.disliked_attribute_tags):
            if len(set(values)) != len(values):
                raise ValueError("category, exclusion and attribute inputs must be unique")
        return self


class GroundedCatalogueProduct(StrictModel):
    """Code-selected trusted numbers plus explicitly untrusted text for the existing agent."""

    product_id: Id
    variant_id: str = Field(min_length=1, max_length=100)
    category: Id
    merchandise_cents: Cents
    width_cm: PositiveCm
    depth_cm: PositiveCm
    height_cm: PositiveCm
    product_url: HttpUrl
    source_attribute_tags: list[Id] = Field(max_length=100)
    untrusted_retailer_text: str = Field(min_length=1, max_length=4000)
    configuration_note: str | None = Field(default=None, max_length=500)


class CatalogueRecommendation(StrictModel):
    facts: GroundedCatalogueProduct
    cosine_similarity: Annotated[FiniteFloat, Field(ge=-1, le=1)]
    media: ProductMedia | None = None
    photo_status: PhotoStatus
    compatible_variant_product_ids: list[Id] = Field(min_length=1, max_length=32)
    related_to_passed_family: bool = False


class CatalogueRecommendations(StrictModel):
    catalogue_snapshot: ContentHash
    media_snapshot: ContentHash
    request_hash: ContentHash
    preference_revision: Annotated[StrictInt, Field(ge=0)]
    space: EmbeddingSpace
    status: Literal["ready", "empty"]
    hits: list[CatalogueRecommendation] = Field(max_length=20)
    excluded: dict[Id, str]
    unsupported_categories: list[CategoryQuery] = Field(max_length=20)
    available_categories: list[Id] = Field(max_length=100)
    fulfilment_mode: Literal["delivery", "self_transport"]
    postal_code: str = Field(pattern=r"^[0-9]{5}$")
    pickup_store_id: Id | None = None
    bed_access_profile: BedAccessProfile
    assessed_at: AwareDatetime
    # The generation step may propose this set; it cannot assert placement or whole-order cost.
    requires_plan_verification: Literal[True] = True

    @model_validator(mode="after")
    def _consistent_hits(self) -> CatalogueRecommendations:
        if (self.status == "ready") != bool(self.hits):
            raise ValueError("recommendation status must match its candidate list")
        ids = [hit.facts.product_id for hit in self.hits]
        if len(set(ids)) != len(ids):
            raise ValueError("recommendations must not duplicate a product")
        return self


class CatalogueRAGContext(StrictModel):
    catalogue_snapshot: ContentHash
    request_hash: ContentHash
    preference_revision: Annotated[StrictInt, Field(ge=0)]
    products: list[GroundedCatalogueProduct] = Field(max_length=20)
    available_categories: list[Id] = Field(max_length=100)
    fulfilment_mode: Literal["delivery", "self_transport"]
    requires_plan_verification: Literal[True] = True
    delivery_cost_status: Literal[
        "complete_order_quote_required", "self_transport_stock_unconfirmed"
    ]
