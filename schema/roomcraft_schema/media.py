"""Exact catalogue photo references; retailer availability is not reuse permission."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import AwareDatetime, Field, HttpUrl, StrictInt, model_validator

from .catalogue import Evidence
from .common import Id, StrictModel
from .embeddings import ContentHash

MediaUse = Literal["external_display", "download", "redistribute", "transform"]
PhotoStatus = Literal["ready", "missing", "rights_unconfirmed", "restricted", "permission_expired"]
Pixels = Annotated[StrictInt, Field(ge=1, le=20000)]


class ImageRights(StrictModel):
    """An operator's sourced rights record, never supplied by the recommendation model."""

    status: Literal["unconfirmed", "permitted", "restricted"]
    permitted_uses: list[MediaUse] = Field(default_factory=list, max_length=4)
    evidence: Evidence | None = None
    scope: str = Field(min_length=1, max_length=1000)
    expires_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def _permission_evidence(self) -> ImageRights:
        if len(set(self.permitted_uses)) != len(self.permitted_uses):
            raise ValueError("media permissions must be unique")
        if self.status == "permitted":
            if not self.evidence or not self.permitted_uses:
                raise ValueError("permitted rights need source evidence and explicit uses")
        elif self.permitted_uses:
            raise ValueError("unconfirmed or restricted rights cannot permit uses")
        if self.expires_at and (not self.evidence or self.expires_at <= self.evidence.observed_at):
            raise ValueError("permission expiry must follow its source observation")
        return self


class PhotoReference(StrictModel):
    original_url: HttpUrl
    source_hash: ContentHash
    evidence: Evidence
    byte_length: Annotated[StrictInt, Field(ge=1, le=50000000)] | None = None
    width_px: Pixels | None = None
    height_px: Pixels | None = None
    mime_type: Literal["image/jpeg", "image/png", "image/webp", "image/avif"] | None = None
    rights: ImageRights

    @model_validator(mode="after")
    def _pixel_pair(self) -> PhotoReference:
        if (self.width_px is None) != (self.height_px is None):
            raise ValueError("image dimensions must be supplied together")
        return self


class ProductMedia(StrictModel):
    product_id: Id
    retailer_id: Id
    variant_id: str = Field(min_length=1, max_length=100)
    product_url: HttpUrl
    # A family groups aesthetics/diversity; it does not assert interchangeable colours.
    family_id: Id
    family_name: str = Field(min_length=1, max_length=160)
    family_evidence: Evidence
    colour_label: str | None = Field(default=None, min_length=1, max_length=160)
    alt_text: str = Field(min_length=1, max_length=300)
    configuration_note: str | None = Field(default=None, max_length=500)
    photo: PhotoReference | None = None
    missing_reason: Literal["not_sourced", "retrieval_failed", "identity_unconfirmed"] | None = None

    @model_validator(mode="after")
    def _photo_or_reason(self) -> ProductMedia:
        if (self.photo is None) == (self.missing_reason is None):
            raise ValueError("provide an exact photo or an explicit missing-photo reason")
        return self


class VariantGroup(StrictModel):
    """Only source-reviewed interchangeable configurations belong in a colour control."""

    id: Id
    label: str = Field(min_length=1, max_length=160)
    product_ids: list[Id] = Field(min_length=2, max_length=32)
    evidence: list[Evidence] = Field(min_length=1, max_length=32)
    configuration: str = Field(min_length=1, max_length=500)

    @model_validator(mode="after")
    def _unique_members(self) -> VariantGroup:
        if len(set(self.product_ids)) != len(self.product_ids):
            raise ValueError("variant-group members must be unique")
        return self


class CatalogueMedia(StrictModel):
    catalogue_snapshot: ContentHash
    recorded_at: AwareDatetime
    products: list[ProductMedia] = Field(max_length=500)
    variant_groups: list[VariantGroup] = Field(default_factory=list, max_length=250)

    @model_validator(mode="after")
    def _unique_identity(self) -> CatalogueMedia:
        ids = [product.product_id for product in self.products]
        variants = [(product.retailer_id, product.variant_id) for product in self.products]
        if len(set(ids)) != len(ids) or len(set(variants)) != len(variants):
            raise ValueError("media product and retailer-variant identities must be unique")
        groups = [group.id for group in self.variant_groups]
        if len(set(groups)) != len(groups):
            raise ValueError("variant-group IDs must be unique")
        members: set[str] = set()
        for group in self.variant_groups:
            if not set(group.product_ids) <= set(ids):
                raise ValueError("variant groups must reference known media products")
            if members.intersection(group.product_ids):
                raise ValueError("a product cannot belong to conflicting variant groups")
            members.update(group.product_ids)
        return self
