"""Exact catalogue photo references; retailer availability is not reuse permission."""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import (
    AwareDatetime,
    Field,
    HttpUrl,
    SerializerFunctionWrapHandler,
    StrictInt,
    field_validator,
    model_serializer,
    model_validator,
)

from .catalogue import Evidence
from .common import Id, StrictModel
from .embeddings import ContentHash

MediaUse = Literal[
    "external_display",
    "download",
    "redistribute",
    "transform",
    "rehost_display",
    "derivative_display",
]
PhotoDisplayUse = Literal["external_display", "rehost_display", "derivative_display"]
PhotoAudience = Literal["public_web", "classroom_demo"]
PhotoStatus = Literal["ready", "missing", "rights_unconfirmed", "restricted", "permission_expired"]
Pixels = Annotated[StrictInt, Field(ge=1, le=20000)]
Swatch = Annotated[str, Field(strict=True, pattern=r"^#[0-9a-fA-F]{6}$")]


class ImageGrantSubject(StrictModel):
    """Exact variant/photo covered by the operator's rights assertion, not a family grant."""

    product_id: Id
    retailer_id: Id
    variant_id: str = Field(min_length=1, max_length=100)
    original_url: HttpUrl
    source_hash: ContentHash


class ImagePermissionGrant(StrictModel):
    """Structured human/operator assertions; schema validation cannot adjudicate a licence.

    The trusted intake process must restrict who supplies these assertions and confirm
    the grantor's authority, licence applicability and all source conditions. A source
    merely mentioning permissions cannot replace an affirmative grant assertion.
    """

    basis: Literal["explicit_licence", "written_rights_holder_grant"]
    grantor: str = Field(min_length=1, max_length=300)
    grant_quote: str = Field(min_length=1, max_length=4000)
    affirmative_grant_confirmed: Literal[True]
    intended_use: Literal["roomcraft_product_recommendations_and_furnishing_plans"]
    audiences: list[PhotoAudience] = Field(min_length=1, max_length=2)
    conditions: str = Field(min_length=1, max_length=2000)
    scope_and_conditions_confirmed: Literal[True]
    subject: ImageGrantSubject
    reviewed_by: str = Field(min_length=1, max_length=300)
    reviewed_at: AwareDatetime

    @field_validator("affirmative_grant_confirmed", "scope_and_conditions_confirmed", mode="before")
    @classmethod
    def _affirmative_flags(cls, value: object) -> object:
        # Literal[True] alone accepts 1; these assertions must be explicit booleans.
        if value is not True:
            raise ValueError("affirmative grant and intended-use conditions must be confirmed")
        return value

    @model_validator(mode="after")
    def _explicit_assertions(self) -> ImagePermissionGrant:
        if len(set(self.audiences)) != len(self.audiences):
            raise ValueError("grant audiences must be unique")
        for value in (self.grantor, self.grant_quote, self.conditions, self.reviewed_by):
            if not value.strip():
                raise ValueError("grant assertion text cannot be blank")
        return self


class ImageRights(StrictModel):
    """An operator's sourced rights record, never supplied by the recommendation model."""

    status: Literal["unconfirmed", "permitted", "restricted"]
    permitted_uses: list[MediaUse] = Field(default_factory=list, max_length=6)
    evidence: Evidence | None = None
    scope: str = Field(min_length=1, max_length=1000)
    expires_at: AwareDatetime | None = None
    grant: ImagePermissionGrant | None = None

    @model_validator(mode="after")
    def _permission_evidence(self) -> ImageRights:
        if len(set(self.permitted_uses)) != len(self.permitted_uses):
            raise ValueError("media permissions must be unique")
        if self.status == "permitted":
            if not self.evidence or not self.permitted_uses or not self.grant:
                raise ValueError(
                    "permitted rights need affirmative grant evidence and explicit uses"
                )
            if self.grant.grant_quote not in self.evidence.excerpt:
                raise ValueError("affirmative grant quote must occur in its source evidence")
            if self.grant.reviewed_at < self.evidence.observed_at:
                raise ValueError("grant review cannot precede its source observation")
        elif self.permitted_uses or self.grant:
            raise ValueError(
                "unconfirmed or restricted rights cannot assert a grant or permit uses"
            )
        if self.expires_at and (not self.evidence or self.expires_at <= self.evidence.observed_at):
            raise ValueError("permission expiry must follow its source observation")
        return self

    @model_serializer(mode="wrap")
    def _preserve_legacy_bytes(self, handler: SerializerFunctionWrapHandler) -> dict:
        result = handler(self)
        if self.grant is None:
            result.pop("grant", None)
        return result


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
        if self.rights.grant and (
            self.rights.grant.subject.original_url != self.original_url
            or self.rights.grant.subject.source_hash != self.source_hash
        ):
            raise ValueError("grant subject must match the exact photo URL and hash")
        return self


class PlanFinish(StrictModel):
    """Approximate illustration colours. These cannot supply geometry, SVG or photo URLs."""

    frame: Swatch
    surface: Swatch


class PlanFinishOverride(StrictModel):
    """Optional operator correction for one exact article and reference photo."""

    product_id: Id
    source_hash: ContentHash
    colours: PlanFinish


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
    plan_finish: PlanFinishOverride | None = None
    missing_reason: Literal["not_sourced", "retrieval_failed", "identity_unconfirmed"] | None = None

    @model_serializer(mode="wrap")
    def _preserve_legacy_bytes(self, handler: SerializerFunctionWrapHandler) -> dict:
        # Published bundle IDs cover the full serialised media manifest.
        result = handler(self)
        if self.plan_finish is None:
            result.pop("plan_finish", None)
        return result

    @model_validator(mode="after")
    def _photo_or_reason(self) -> ProductMedia:
        if (self.photo is None) == (self.missing_reason is None):
            raise ValueError("provide an exact photo or an explicit missing-photo reason")
        if self.plan_finish and (
            self.photo is None
            or self.plan_finish.product_id != self.product_id
            or self.plan_finish.source_hash != self.photo.source_hash
        ):
            raise ValueError("plan finish must match the exact product and photo")
        if self.photo and self.photo.rights.grant:
            subject = self.photo.rights.grant.subject
            if (
                subject.product_id != self.product_id
                or subject.retailer_id != self.retailer_id
                or subject.variant_id != self.variant_id
            ):
                raise ValueError("grant subject must match the exact product and retailer variant")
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
