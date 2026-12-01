"""Proposed aesthetic hints are separate from sourced retailer attributes and fit rules."""

from __future__ import annotations

from typing import Literal

from pydantic import AwareDatetime, Field, model_validator

from .common import Id, StrictModel
from .embeddings import ContentHash


class ThemeDefinition(StrictModel):
    id: Id
    description: str = Field(min_length=1, max_length=1000)
    rationale: str = Field(min_length=1, max_length=2000)


class ThemeAssignment(StrictModel):
    theme: Id
    role: Literal["core", "coordinating_accent"]


class ProductThemeHints(StrictModel):
    product_id: Id
    image_hash: ContentHash
    assignments: list[ThemeAssignment] = Field(max_length=32)
    note: str | None = Field(default=None, max_length=1000)

    @model_validator(mode="after")
    def _unique_themes(self) -> ProductThemeHints:
        themes = [assignment.theme for assignment in self.assignments]
        if len(set(themes)) != len(themes):
            raise ValueError("theme assignments must be unique")
        return self


class CatalogueThemeHints(StrictModel):
    catalogue_snapshot: ContentHash
    recorded_at: AwareDatetime
    review_status: Literal["proposed_human_review_pending"]
    method: str = Field(min_length=1, max_length=2000)
    themes: list[ThemeDefinition] = Field(min_length=1, max_length=32)
    products: list[ProductThemeHints] = Field(max_length=500)

    @model_validator(mode="after")
    def _references(self) -> CatalogueThemeHints:
        theme_ids = [theme.id for theme in self.themes]
        product_ids = [product.product_id for product in self.products]
        if len(set(theme_ids)) != len(theme_ids) or len(set(product_ids)) != len(product_ids):
            raise ValueError("theme and product IDs must be unique")
        for product in self.products:
            if any(assignment.theme not in theme_ids for assignment in product.assignments):
                raise ValueError("assignments must reference defined themes")
        return self
