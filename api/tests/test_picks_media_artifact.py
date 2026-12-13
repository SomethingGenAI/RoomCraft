"""Portable identity checks; they do not authenticate ignored source bytes or licences."""

from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path

from roomcraft_api.catalogue import catalogue_snapshot_id
from roomcraft_api.catalogue_bundle import read_bundle
from roomcraft_api.catalogue_media import CatalogueMediaIndex, photo_status
from roomcraft_api.embeddings import content_hash
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_schema.media import CatalogueMedia

DATA = Path(__file__).resolve().parents[2] / "data" / "catalogue"


def test_legacy_unconfirmed_media_and_bundle_keep_their_serialization_identity() -> None:
    """Recorded before the grant extension; new absent fields must not change old IDs."""
    payload = json.loads((DATA / "picks-media.json").read_bytes())
    media = CatalogueMedia.model_validate(payload)
    assert media.model_dump(mode="json") == payload
    # Old nulls remain present; only the new, absent grant field is omitted.
    for record in media.products:
        rights = record.photo.rights.model_dump(mode="json")
        assert "evidence" in rights and rights["expires_at"] is None
        assert "grant" not in rights
    assert content_hash(media.model_dump_json().encode()) == (
        "sha256:d592fbc666436bd45f58c854df0c362d7ad8cca36916e24679346834a7ea694f"
    )
    catalogue = CatalogueFile.model_validate_json(
        (DATA / "expanded-beta-catalogue.json").read_bytes()
    )
    bundle = read_bundle(
        catalogue, DATA / "picks-media.json", DATA / "expanded-image-vectors-2026-11-30.json"
    )
    assert bundle.id == "sha256:6a7c0928c3ed88722f79958dded110901a36530bea596631d94cb41a44da1139"


def test_all_current_product_photos_match_their_exact_variant() -> None:
    catalogue = CatalogueFile.model_validate_json(
        (DATA / "expanded-beta-catalogue.json").read_bytes()
    )
    media = CatalogueMedia.model_validate_json((DATA / "picks-media.json").read_bytes())
    index = CatalogueMediaIndex(catalogue, media)
    assert media.catalogue_snapshot == catalogue_snapshot_id(catalogue)
    assert {record.product_id for record in media.products} == {
        product.id for product in catalogue.products
    }
    assert len(media.products) == 80
    assert len(media.variant_groups) == 21
    assert sum(len(group.product_ids) for group in media.variant_groups) == 46
    for product in catalogue.products:
        record = index.get(product.id)
        assert record.variant_id == product.variant_id
        assert record.photo.original_url == product.image_url
        assert record.photo.source_hash == product.image_sha256
        assert record.photo.width_px == record.photo.height_px == 1400
        assert record.photo.mime_type == "image/jpeg"
        assert record.photo.evidence.observed_at <= media.recorded_at
        assert record.family_evidence.observed_at <= media.recorded_at
        assert record.photo.rights.status == "unconfirmed"
        assert not record.photo.rights.permitted_uses
        assert photo_status(record, as_of=datetime.fromisoformat("2026-12-01T18:00:00+00:00")) == (
            "rights_unconfirmed"
        )


def test_same_family_size_or_category_changes_do_not_become_colour_choices() -> None:
    catalogue = CatalogueFile.model_validate_json(
        (DATA / "expanded-beta-catalogue.json").read_bytes()
    )
    media = CatalogueMedia.model_validate_json((DATA / "picks-media.json").read_bytes())
    index = CatalogueMediaIndex(catalogue, media)
    assert "ikea_59417252" not in index.variant_ids("ikea_69416884")
    assert "ikea_80449901" not in index.variant_ids("ikea_90449905")
    assert "ikea_60506898" not in index.variant_ids("ikea_10624413")
    assert set(index.variant_ids("ikea_00457235")) == {"ikea_00457235", "ikea_60446786"}
