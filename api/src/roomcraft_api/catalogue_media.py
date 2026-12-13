"""Source-bound media lookup. This neither fetches URLs nor approves image rights."""

from __future__ import annotations

from datetime import datetime

from pydantic import ValidationError

from roomcraft_schema.catalogue import CatalogueFile, CatalogueProduct
from roomcraft_schema.media import (
    CatalogueMedia,
    PhotoAudience,
    PhotoDisplayUse,
    PhotoStatus,
    ProductMedia,
)

from .catalogue import catalogue_snapshot_id, centimetres


def photo_status(
    record: ProductMedia,
    *,
    as_of: datetime,
    display_use: PhotoDisplayUse = "external_display",
    audience: PhotoAudience = "public_web",
) -> PhotoStatus:
    """Assess the exact asserted display scope; default is an original-URL public UI.

    A ready result enforces a sourced operator assertion, not a legal determination.
    Downloads, redistribution or transformation alone never grant display permission.
    """
    if as_of.tzinfo is None or as_of.utcoffset() is None:
        raise ValueError("media assessment requires an aware timestamp")
    if display_use not in ("external_display", "rehost_display", "derivative_display"):
        raise ValueError("unknown photo display use")
    if audience not in ("public_web", "classroom_demo"):
        raise ValueError("unknown photo audience")
    if record.photo is None:
        return "missing"
    # Pydantic instances can be mutated/copied without validation by library callers.
    # Recheck the grant, source quote and exact subject before emitting ready.
    try:
        record = ProductMedia.model_validate(record.model_dump())
    except ValidationError:
        return "rights_unconfirmed"
    rights = record.photo.rights
    if rights.status == "restricted":
        return "restricted"
    if rights.status != "permitted" or display_use not in rights.permitted_uses:
        return "rights_unconfirmed"
    grant = rights.grant
    if (
        rights.evidence is None
        or rights.evidence.observed_at > as_of
        or grant is None
        or grant.reviewed_at > as_of
        or audience not in grant.audiences
        or record.photo.evidence.observed_at > as_of
    ):
        return "rights_unconfirmed"
    if rights.expires_at and as_of >= rights.expires_at:
        return "permission_expired"
    return "ready"


class CatalogueMediaIndex:
    """Immutable joins against the exact trusted catalogue, not a model's media mapping."""

    def __init__(self, catalogue: CatalogueFile, media: CatalogueMedia) -> None:
        catalogue = CatalogueFile.model_validate(catalogue.model_dump())
        media = CatalogueMedia.model_validate(media.model_dump())
        self.snapshot_id = catalogue_snapshot_id(catalogue)
        if media.catalogue_snapshot != self.snapshot_id:
            raise ValueError("media manifest refers to another catalogue snapshot")
        products = {product.id: product for product in catalogue.products}
        self._records: dict[str, ProductMedia] = {}
        for record in media.products:
            product = products.get(record.product_id)
            if product is None or (
                record.retailer_id != product.retailer_id
                or record.variant_id != product.variant_id
                or record.product_url != product.product_url
            ):
                raise ValueError("media identity does not match the exact catalogue variant")
            if record.photo and (
                record.photo.original_url != product.image_url
                or record.photo.source_hash != product.image_sha256
            ):
                raise ValueError("media photo does not match the catalogue image URL and hash")
            self._records[record.product_id] = record
        self._groups: dict[str, tuple[str, ...]] = {}
        for group in media.variant_groups:
            members = [products[product_id] for product_id in group.product_ids]
            if len({_variant_configuration(product) for product in members}) != 1:
                raise ValueError("colour choices must share a supported assembled configuration")
            self._groups[group.id] = tuple(group.product_ids)

    def get(self, product_id: str) -> ProductMedia | None:
        """Return a defensive copy; an absent mapping must use a missing-image fallback."""
        record = self._records.get(product_id)
        return record.model_copy(deep=True) if record else None

    def variant_ids(self, product_id: str) -> tuple[str, ...]:
        """Only explicit reviewed groups yield choices; the default is the exact item alone."""
        for members in self._groups.values():
            if product_id in members:
                return members
        return (product_id,) if product_id in self._records else ()


def _variant_configuration(product: CatalogueProduct) -> tuple[object, ...]:
    dimensions = product.assembly.dimensions if product.assembly else product.dimensions
    if dimensions is None or dimensions.kind != "assembled":
        raise ValueError("variant groups require exact assembled dimensions")
    return (
        product.category,
        tuple(
            centimetres(value) for value in (dimensions.width, dimensions.depth, dimensions.height)
        ),
        product.installation,
        tuple(product.access_sides),
        tuple(product.required_component_ids),
    )
