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
    ImageGrantSubject,
    ImagePermissionGrant,
    ImageRights,
    MediaUse,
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


@pytest.mark.parametrize(
    "change",
    ["another_product", "changed_photo", "missing_photo", "url", "alpha", "geometry"],
)
def test_plan_finish_requires_exact_product_photo_and_two_solid_colours(
    catalogue: CatalogueFile, change: str
) -> None:
    record = _record(catalogue)
    data = record.model_dump(mode="json")
    assert "plan_finish" not in data
    data["plan_finish"] = {
        "product_id": record.product_id,
        "source_hash": record.photo.source_hash,
        "colours": {"frame": "#dec199", "surface": "#aaa59f"},
    }
    if change == "another_product":
        data["plan_finish"]["product_id"] = "another"
    elif change == "changed_photo":
        data["photo"]["source_hash"] = "sha256:" + "b" * 64
    elif change == "missing_photo":
        data.update(photo=None, missing_reason="not_sourced")
    elif change == "url":
        data["plan_finish"]["colours"]["frame"] = "url(https://example.test/x)"
    elif change == "alpha":
        data["plan_finish"]["colours"]["surface"] = "#00000000"
    else:
        data["plan_finish"]["colours"]["width_cm"] = 1
    with pytest.raises(ValidationError):
        ProductMedia.model_validate(data)


def _permitted_rights(record: ProductMedia, *, uses: list[MediaUse] | None = None) -> ImageRights:
    """Fictional assertion for contract tests; no real licence/reviewer is represented."""
    quote = (
        "FICTIONAL TEST GRANT: Synthetic Holder grants RoomCraft the explicitly recorded "
        "display uses for product recommendations and furnishing plans."
    )
    return ImageRights(
        status="permitted",
        permitted_uses=uses if uses is not None else ["external_display"],
        evidence=_evidence().model_copy(update={"excerpt": quote}),
        scope="Fictional contract fixture only, not actual image-use permission.",
        grant=ImagePermissionGrant(
            basis="written_rights_holder_grant",
            grantor="Synthetic Holder (fictional)",
            grant_quote=quote,
            affirmative_grant_confirmed=True,
            intended_use="roomcraft_product_recommendations_and_furnishing_plans",
            audiences=["public_web", "classroom_demo"],
            conditions="No additional conditions in this fictional contract fixture.",
            scope_and_conditions_confirmed=True,
            subject=ImageGrantSubject(
                product_id=record.product_id,
                retailer_id=record.retailer_id,
                variant_id=record.variant_id,
                original_url=record.photo.original_url,
                source_hash=record.photo.source_hash,
            ),
            reviewed_by="Synthetic fixture operator (not a human approval)",
            reviewed_at=NOW - timedelta(minutes=30),
        ),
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


@pytest.mark.parametrize(
    "excerpt",
    [
        "Permission has not been established for these product photos.",
        "Product-photo permission enquiries should be sent to the press team.",
        "A public URL is available; downloading succeeded.",
        "Copyright attribution: the synthetic rights holder.",
    ],
)
def test_non_grant_evidence_cannot_be_marked_permitted(excerpt: str) -> None:
    evidence = _evidence().model_copy(update={"excerpt": excerpt})
    with pytest.raises(ValidationError, match="grant"):
        ImageRights(
            status="permitted",
            permitted_uses=["external_display"],
            evidence=evidence,
            scope="RoomCraft product recommendations and furnishing plans.",
        )


def test_permission_scopes_and_exclusive_expiry(catalogue: CatalogueFile) -> None:
    record = _record(catalogue)
    record.photo.rights = _permitted_rights(record)
    record.photo.rights.expires_at = NOW
    assert photo_status(record, as_of=NOW - timedelta(microseconds=1)) == "ready"
    assert photo_status(record, as_of=NOW) == "permission_expired"
    assert photo_status(record, as_of=NOW - timedelta(hours=2)) == "rights_unconfirmed"
    assert photo_status(record, as_of=NOW - timedelta(minutes=31)) == "rights_unconfirmed"
    assert photo_status(record, as_of=NOW - timedelta(minutes=30)) == "ready"
    record.photo.rights.permitted_uses = ["download"]
    assert photo_status(record, as_of=NOW) == "rights_unconfirmed"
    with pytest.raises(ValueError, match="aware"):
        photo_status(record, as_of=NOW.replace(tzinfo=None))


def test_operator_can_record_an_already_expired_grant_without_enabling_display(
    catalogue: CatalogueFile,
) -> None:
    record = _record(catalogue)
    data = _permitted_rights(record).model_dump()
    data["expires_at"] = NOW - timedelta(minutes=45)
    record.photo.rights = ImageRights.model_validate(data)
    assert photo_status(record, as_of=NOW) == "permission_expired"


@pytest.mark.parametrize("use", ["download", "redistribute", "transform"])
def test_non_display_use_does_not_allow_any_display(
    catalogue: CatalogueFile, use: MediaUse
) -> None:
    record = _record(catalogue)
    record.photo.rights = _permitted_rights(record, uses=[use])
    for display in ("external_display", "rehost_display", "derivative_display"):
        assert photo_status(record, as_of=NOW, display_use=display) == "rights_unconfirmed"


@pytest.mark.parametrize("display", ["external_display", "rehost_display", "derivative_display"])
def test_display_scopes_require_their_own_explicit_grant(
    catalogue: CatalogueFile, display: str
) -> None:
    record = _record(catalogue)
    record.photo.rights = _permitted_rights(record, uses=[display])
    for requested in ("external_display", "rehost_display", "derivative_display"):
        expected = "ready" if requested == display else "rights_unconfirmed"
        assert photo_status(record, as_of=NOW, display_use=requested) == expected


def test_classroom_scope_does_not_allow_public_web_display(catalogue: CatalogueFile) -> None:
    record = _record(catalogue)
    record.photo.rights = _permitted_rights(record)
    record.photo.rights.grant.audiences = ["classroom_demo"]
    assert photo_status(record, as_of=NOW) == "rights_unconfirmed"
    assert photo_status(record, as_of=NOW, audience="classroom_demo") == "ready"


@pytest.mark.parametrize(
    "field,value",
    [
        ("basis", "permission_enquiry"),
        ("affirmative_grant_confirmed", False),
        ("affirmative_grant_confirmed", 1),
        ("scope_and_conditions_confirmed", False),
        ("intended_use", "press_only"),
        ("audiences", []),
        ("audiences", ["public_web", "public_web"]),
        ("conditions", " "),
        ("grantor", " "),
        ("reviewed_by", " "),
        ("reviewed_at", NOW - timedelta(hours=2)),
    ],
)
def test_absent_or_unconfirmed_grant_basis_scope_and_review_fail_validation(
    catalogue: CatalogueFile, field: str, value: object
) -> None:
    data = _permitted_rights(_record(catalogue)).model_dump()
    data["grant"][field] = value
    with pytest.raises(ValidationError):
        ImageRights.model_validate(data)
    del data["grant"][field]
    with pytest.raises(ValidationError):
        ImageRights.model_validate(data)


@pytest.mark.parametrize(
    "excerpt",
    [
        "Permission is missing.",
        "Contact the press team about permission.",
        "Copyright credit only.",
    ],
)
def test_grant_quote_must_be_present_in_the_actual_source(
    catalogue: CatalogueFile, excerpt: str
) -> None:
    record = _record(catalogue)
    rights = _permitted_rights(record)
    rights.evidence.excerpt = excerpt
    with pytest.raises(ValidationError, match="quote"):
        ImageRights.model_validate(rights.model_dump())
    # An unvalidated library mutation is also blocked at the display boundary.
    record.photo.rights = rights
    assert photo_status(record, as_of=NOW) == "rights_unconfirmed"


@pytest.mark.parametrize(
    "field,value",
    [
        ("product_id", "other"),
        ("retailer_id", "other"),
        ("variant_id", "other"),
        ("original_url", "https://example.test/other.jpg"),
        ("source_hash", "sha256:" + "b" * 64),
    ],
)
def test_grant_cannot_be_reused_for_another_exact_subject(
    catalogue: CatalogueFile, field: str, value: str
) -> None:
    record = _record(catalogue)
    record.photo.rights = _permitted_rights(record)
    data = record.model_dump()
    data["photo"]["rights"]["grant"]["subject"][field] = value
    with pytest.raises(ValidationError, match="grant subject"):
        ProductMedia.model_validate(data)
    setattr(
        record.photo.rights.grant.subject,
        field,
        HttpUrl(value) if field == "original_url" else value,
    )
    assert photo_status(record, as_of=NOW) == "rights_unconfirmed"


def test_explicit_licence_basis_is_a_structured_assertion(catalogue: CatalogueFile) -> None:
    record = _record(catalogue)
    data = _permitted_rights(record).model_dump()
    data["grant"]["basis"] = "explicit_licence"
    record.photo.rights = ImageRights.model_validate(data)
    assert photo_status(record, as_of=NOW) == "ready"


def test_unvalidated_missing_and_future_grants_never_become_ready(catalogue: CatalogueFile) -> None:
    record = _record(catalogue)
    record.photo.rights = _permitted_rights(record)
    record.photo.rights.grant.reviewed_at = NOW + timedelta(seconds=1)
    assert photo_status(record, as_of=NOW) == "rights_unconfirmed"
    record.photo.rights.grant = None
    assert photo_status(record, as_of=NOW) == "rights_unconfirmed"


def test_future_photo_observation_and_unknown_display_scope_fail_closed(
    catalogue: CatalogueFile,
) -> None:
    record = _record(catalogue)
    record.photo.rights = _permitted_rights(record)
    record.photo.evidence.observed_at = NOW + timedelta(seconds=1)
    assert photo_status(record, as_of=NOW) == "rights_unconfirmed"
    with pytest.raises(ValueError, match="display use"):
        photo_status(record, as_of=NOW, display_use="download")
    with pytest.raises(ValueError, match="audience"):
        photo_status(record, as_of=NOW, audience="unbounded")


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
