"""Media references never silently acquire identity or image-reuse permission."""

from __future__ import annotations

from datetime import timedelta

import pytest
from catalogue_fixtures import NOW, approve_record
from pydantic import HttpUrl, ValidationError

from roomcraft_api.catalogue import catalogue_snapshot_id
from roomcraft_api.catalogue_media import CatalogueMediaIndex, photo_status
from roomcraft_schema.catalogue import CatalogueFile, Evidence
from roomcraft_schema.media import (
    CatalogueMedia,
    ImageRights,
    PhotoReference,
    ProductMedia,
    VariantGroup,
)


def _evidence() -> Evidence:
    return Evidence(
        url="https://example.test/permission",
        observed_at=NOW - timedelta(hours=1),
        locator="Synthetic test permission, not real retailer evidence",
        excerpt="Only for this synthetic contract case.",
    )


def _record(catalogue: CatalogueFile) -> ProductMedia:
    product = catalogue.products[0]
    product.image_url = HttpUrl("https://example.test/exact-product.jpg")
    product.image_sha256 = "sha256:" + "a" * 64
    approve_record(product)
    return ProductMedia(
        product_id=product.id,
        retailer_id=product.retailer_id,
        variant_id=product.variant_id,
        product_url=product.product_url,
        family_id="test_family",
        family_name="Synthetic test family",
        family_evidence=_evidence(),
        alt_text="Synthetic test product photo",
        photo=PhotoReference(
            original_url=product.image_url,
            source_hash=product.image_sha256,
            evidence=_evidence(),
            rights=ImageRights(status="unconfirmed", scope="Permission not established."),
        ),
    )


def _manifest(catalogue: CatalogueFile, record: ProductMedia) -> CatalogueMedia:
    return CatalogueMedia(
        catalogue_snapshot=catalogue_snapshot_id(catalogue),
        recorded_at=NOW,
        products=[record],
    )


def test_exact_media_identity_and_defensive_lookup(catalogue: CatalogueFile) -> None:
    record = _record(catalogue)
    index = CatalogueMediaIndex(catalogue, _manifest(catalogue, record))
    result = index.get(record.product_id)
    assert result == record
    result.alt_text = "caller mutation"
    assert index.get(record.product_id).alt_text == "Synthetic test product photo"
    assert index.get("unknown") is None
    assert index.variant_ids(record.product_id) == (record.product_id,)
    assert index.variant_ids("unknown") == ()


@pytest.mark.parametrize("field", ["product_id", "retailer_id", "variant_id", "product_url"])
def test_mismatched_variant_identity_is_rejected(catalogue: CatalogueFile, field: str) -> None:
    record = _record(catalogue)
    setattr(
        record, field, HttpUrl("https://example.test/other") if field == "product_url" else "wrong"
    )
    with pytest.raises(ValueError, match="identity"):
        CatalogueMediaIndex(catalogue, _manifest(catalogue, record))


@pytest.mark.parametrize("field", ["original_url", "source_hash"])
def test_wrong_or_changed_photo_is_rejected(catalogue: CatalogueFile, field: str) -> None:
    record = _record(catalogue)
    setattr(
        record.photo,
        field,
        HttpUrl("https://example.test/other.jpg")
        if field == "original_url"
        else "sha256:" + "b" * 64,
    )
    with pytest.raises(ValueError, match="photo"):
        CatalogueMediaIndex(catalogue, _manifest(catalogue, record))


def test_stale_catalogue_binding_is_rejected(catalogue: CatalogueFile) -> None:
    record = _record(catalogue)
    media = _manifest(catalogue, record)
    catalogue.products[0].title = "new source fact"
    with pytest.raises(ValueError, match="snapshot"):
        CatalogueMediaIndex(catalogue, media)


def test_image_reference_and_public_url_do_not_grant_display(catalogue: CatalogueFile) -> None:
    record = _record(catalogue)
    assert photo_status(record, as_of=NOW) == "rights_unconfirmed"
    record.photo.rights = ImageRights(
        status="restricted", evidence=_evidence(), scope="Synthetic restriction."
    )
    assert photo_status(record, as_of=NOW) == "restricted"


def test_permission_scopes_and_exclusive_expiry(catalogue: CatalogueFile) -> None:
    record = _record(catalogue)
    record.photo.rights = ImageRights(
        status="permitted",
        permitted_uses=["external_display"],
        evidence=_evidence(),
        scope="Synthetic external-display permission only.",
        expires_at=NOW,
    )
    assert photo_status(record, as_of=NOW - timedelta(microseconds=1)) == "ready"
    assert photo_status(record, as_of=NOW) == "permission_expired"
    assert photo_status(record, as_of=NOW - timedelta(hours=2)) == "rights_unconfirmed"
    record.photo.rights.permitted_uses = ["download"]
    assert photo_status(record, as_of=NOW) == "rights_unconfirmed"
    with pytest.raises(ValueError, match="aware"):
        photo_status(record, as_of=NOW.replace(tzinfo=None))


@pytest.mark.parametrize(
    "change",
    [
        {"status": "permitted", "permitted_uses": ["external_display"]},
        {"status": "unconfirmed", "permitted_uses": ["external_display"]},
        {"status": "restricted", "permitted_uses": ["download"]},
        {"status": "permitted", "evidence": _evidence()},
        {
            "status": "permitted",
            "evidence": _evidence(),
            "permitted_uses": ["download", "download"],
        },
        {"status": "unconfirmed", "evidence": _evidence(), "expires_at": NOW - timedelta(hours=1)},
    ],
)
def test_unsubstantiated_or_contradictory_permissions_are_invalid(change: dict) -> None:
    with pytest.raises(ValidationError):
        ImageRights.model_validate({"status": "unconfirmed", "scope": "Synthetic", **change})


def test_missing_photo_requires_honest_reason(catalogue: CatalogueFile) -> None:
    record = _record(catalogue)
    data = record.model_dump()
    data["photo"] = None
    with pytest.raises(ValidationError):
        ProductMedia.model_validate(data)
    data["missing_reason"] = "retrieval_failed"
    missing = ProductMedia.model_validate(data)
    assert photo_status(missing, as_of=NOW) == "missing"
    data["photo"] = record.photo.model_dump()
    with pytest.raises(ValidationError):
        ProductMedia.model_validate(data)


@pytest.mark.parametrize(
    "field,value",
    [
        ("width_px", 0),
        ("width_px", True),
        ("width_px", 1.5),
        ("width_px", 1400),
        ("byte_length", 0),
        ("mime_type", "image/svg+xml"),
    ],
)
def test_invalid_or_partial_image_metadata_is_rejected(
    catalogue: CatalogueFile, field: str, value: object
) -> None:
    data = _record(catalogue).photo.model_dump()
    data[field] = value
    with pytest.raises(ValidationError):
        PhotoReference.model_validate(data)


def test_duplicate_media_and_unknown_variant_group_are_rejected(catalogue: CatalogueFile) -> None:
    record = _record(catalogue)
    data = _manifest(catalogue, record).model_dump()
    data["products"].append(record.model_dump())
    with pytest.raises(ValidationError):
        CatalogueMedia.model_validate(data)
    data["products"].pop()
    data["variant_groups"] = [
        VariantGroup(
            id="test_group",
            label="Test",
            product_ids=[record.product_id, "unknown"],
            evidence=[_evidence()],
            configuration="Synthetic test config",
        ).model_dump()
    ]
    with pytest.raises(ValidationError):
        CatalogueMedia.model_validate(data)


def test_variant_group_keeps_each_photo_and_rejects_changed_size(catalogue: CatalogueFile) -> None:
    first = _record(catalogue)
    second_product = catalogue.products[0].model_copy(deep=True)
    second_product.id = "second"
    second_product.variant_id = "second_variant"
    second_product.image_sha256 = "sha256:" + "b" * 64
    catalogue.products.append(second_product)
    second = first.model_copy(deep=True)
    second.product_id = "second"
    second.variant_id = "second_variant"
    second.photo.source_hash = second_product.image_sha256
    media = _manifest(catalogue, first)
    media.products.append(second)
    media.variant_groups = [
        VariantGroup(
            id="test_group",
            label="Test",
            product_ids=[first.product_id, "second"],
            evidence=[_evidence()],
            configuration="Synthetic same-size colour choices",
        )
    ]
    index = CatalogueMediaIndex(catalogue, media)
    assert index.variant_ids(first.product_id) == (first.product_id, "second")
    assert index.get("second").photo.source_hash != index.get(first.product_id).photo.source_hash
    second_product.dimensions.width.value = "999"
    media.catalogue_snapshot = catalogue_snapshot_id(catalogue)
    with pytest.raises(ValueError, match="configuration"):
        CatalogueMediaIndex(catalogue, media)
