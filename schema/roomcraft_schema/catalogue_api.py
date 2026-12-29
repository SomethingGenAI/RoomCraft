"""HTTP catalogue views and style requests; product facts stay server-owned.

Boundary owners: Nam (A), Zishan/Ishani (B); Dennis reviews the existing UI wiring.
"""

from __future__ import annotations

from typing import Annotated

from pydantic import AwareDatetime, Field, HttpUrl, model_validator

from .commerce import FulfilmentMode
from .common import Cents, Id, StrictModel
from .embeddings import ContentHash
from .media import PhotoStatus, PlanFinish
from .plan import ProductSnapshot
from .recommendations import (
    CatalogueRecommendations,
    CategoryQuery,
    GroundedCatalogueProduct,
    ProductFeedback,
)


class CatalogueProductView(StrictModel):
    facts: GroundedCatalogueProduct
    title: str
    retailer_id: Id
    colour_label: str | None
    image_url: HttpUrl | None
    image_alt: str
    photo_status: PhotoStatus
    compatible_variant_product_ids: list[Id]
    price_checked_at: AwareDatetime
    plan_finish: PlanFinish | None = None
    planning_snapshot: ProductSnapshot | None = Field(
        default=None,
        description=(
            "Validated catalogue geometry and directional operating clearances for a draft "
            "preview. This is not a room-fit certificate or an ergonomic assessment."
        ),
    )

    @model_validator(mode="after")
    def _snapshot_matches_facts(self) -> CatalogueProductView:
        snapshot = self.planning_snapshot
        if snapshot is not None:
            if (snapshot.w_cm, snapshot.d_cm, snapshot.height_cm, snapshot.price_cents) != (
                self.facts.width_cm,
                self.facts.depth_cm,
                self.facts.height_cm,
                self.facts.merchandise_cents,
            ):
                raise ValueError("planning snapshot must match the exact displayed product facts")
            if snapshot.purchase_lines and (
                snapshot.purchase_lines[0].product_id != self.facts.product_id
                or snapshot.purchase_lines[0].quantity != 1
            ):
                raise ValueError("planning assembly snapshot must match its exact base product")
        return self


class CatalogueView(StrictModel):
    catalogue_snapshot: ContentHash
    bundle_id: ContentHash
    products: list[CatalogueProductView]
    available_categories: list[Id]
    excluded: dict[Id, list[str]]
    assessed_at: AwareDatetime


class StyleRecommendationsRequest(StrictModel):
    catalogue_snapshot: ContentHash
    preference_revision: Annotated[int, Field(strict=True, ge=0)]
    style_text: str = Field(min_length=1, max_length=3000)
    budget_cents: Cents
    categories: list[CategoryQuery] = Field(default_factory=list, max_length=20)
    limit: Annotated[int, Field(strict=True, ge=1, le=20)] = 2
    feedback: list[ProductFeedback] = Field(default_factory=list, max_length=500)
    exclude_product_ids: list[Id] = Field(default_factory=list, max_length=500)
    disliked_attribute_tags: list[Id] = Field(default_factory=list, max_length=64)
    postal_code: str = Field(default="80331", pattern=r"^[0-9]{5}$")
    fulfilment_mode: FulfilmentMode = "delivery"
    pickup_store_id: Id | None = None


class StyleRecommendationsResponse(StrictModel):
    ranking: CatalogueRecommendations
    products: list[CatalogueProductView]
