"""Real PostgreSQL bundle boundaries, with synthetic evidence and existing source files."""

from __future__ import annotations

from pathlib import Path

import psycopg
import pytest
from catalogue_fixtures import NOW
from test_catalogue_media import _manifest, _record
from test_catalogue_store import Database
from test_catalogue_store import database as database

from roomcraft_api.catalogue import catalogue_snapshot_id
from roomcraft_api.catalogue_bundle import CatalogueBundleStore, RetrievalBundle, read_bundle
from roomcraft_api.catalogue_store import CatalogueStoreError, ConcurrentCatalogueUpdate
from roomcraft_schema import CatalogueFile, EmbeddingSpace, EmbeddingVector


@pytest.fixture
def bundle(catalogue: CatalogueFile) -> RetrievalBundle:
    record = _record(catalogue)
    space = EmbeddingSpace(
        provider="google",
        model="synthetic",
        model_revision="1",
        dimensions=2,
        recipe_id="synthetic",
    )
    return RetrievalBundle(
        catalogue_snapshot=catalogue_snapshot_id(catalogue),
        media=_manifest(catalogue, record),
        space=space,
        vectors={
            record.product_id: EmbeddingVector(
                space=space,
                input_kind="image",
                source_hash=record.photo.source_hash,
                values=[1.0, 0.0],
                created_at=NOW,
            )
        },
    )


def test_bundle_rejects_provider_only_mismatch(
    catalogue: CatalogueFile, bundle: RetrievalBundle
) -> None:
    bundle.space = EmbeddingSpace.model_validate(
        {**bundle.space.model_dump(), "provider": "bedrock"}
    )
    with pytest.raises(CatalogueStoreError, match="BUNDLE_VECTOR_MISMATCH"):
        bundle.validate_against(catalogue)
    for vector in bundle.vectors.values():
        vector.space = bundle.space
    bundle.validate_against(catalogue)
    assert RetrievalBundle.model_validate_json(bundle.model_dump_json()) == bundle


def test_complete_bundle_round_trip_and_immutable_idempotent_import(
    database: Database, catalogue: CatalogueFile, bundle: RetrievalBundle
) -> None:
    with database.connect() as connection:
        store = CatalogueBundleStore(connection)
        with pytest.raises(CatalogueStoreError, match="EMPTY_CATALOGUE"):
            store.current()
        first = store.import_bundle(catalogue, bundle, expected_current=None, expected_bundle=None)
        assert first == bundle.id
        assert (
            store.import_bundle(catalogue, bundle, expected_current=None, expected_bundle=None)
            == first
        )
        assert store.current() == (catalogue, bundle)
        assert (
            connection.execute("SELECT count(*) FROM catalogue_retrieval_bundles").fetchone()[0]
            == 1
        )
        with pytest.raises(psycopg.errors.RaiseException):
            connection.execute("DELETE FROM catalogue_retrieval_bundles")
    # A new connection/process reads stored data without the source files.
    with database.connect() as connection:
        assert CatalogueBundleStore(connection).current() == (catalogue, bundle)


def test_media_only_update_requires_exact_bundle_and_retains_old_version(
    database: Database, catalogue: CatalogueFile, bundle: RetrievalBundle
) -> None:
    changed = bundle.model_copy(deep=True)
    changed.media.products[0].alt_text = "New synthetic description"
    with database.connect() as connection:
        store = CatalogueBundleStore(connection)
        first = store.import_bundle(catalogue, bundle, expected_current=None, expected_bundle=None)
        with pytest.raises(ConcurrentCatalogueUpdate, match="CURRENT_BUNDLE_CHANGED"):
            store.import_bundle(
                catalogue, changed, expected_current=bundle.catalogue_snapshot, expected_bundle=None
            )
        assert store.current()[1] == bundle
        second = store.import_bundle(
            catalogue, changed, expected_current=bundle.catalogue_snapshot, expected_bundle=first
        )
        assert second != first and store.current()[1] == changed
        assert store.load(first)[1] == bundle
        store.import_bundle(
            catalogue, bundle, expected_current=bundle.catalogue_snapshot, expected_bundle=second
        )
        assert store.current()[1] == bundle


@pytest.mark.parametrize("change", ["snapshot", "variant", "image", "model", "kind", "unknown"])
def test_invalid_bundle_never_changes_database(
    database: Database, catalogue: CatalogueFile, bundle: RetrievalBundle, change: str
) -> None:
    changed = bundle.model_copy(deep=True)
    vector = next(iter(changed.vectors.values()))
    if change == "snapshot":
        changed.catalogue_snapshot = "sha256:" + "0" * 64
    elif change == "variant":
        changed.media.products[0].variant_id = "another"
    elif change == "image":
        vector.source_hash = "sha256:" + "0" * 64
    elif change == "model":
        vector.space = vector.space.model_copy(deep=True)
        vector.space.model_revision = "wrong"
    elif change == "kind":
        vector.input_kind = "text"
    else:
        changed.vectors["unknown"] = vector
    with database.connect() as connection:
        store = CatalogueBundleStore(connection)
        with pytest.raises((CatalogueStoreError, ValueError)):
            store.import_bundle(catalogue, changed, expected_current=None, expected_bundle=None)
        assert store.catalogues.current_id() is None
        assert connection.execute("SELECT count(*) FROM catalogue_snapshots").fetchone()[0] == 0


def test_legacy_catalogue_refresh_cannot_reuse_an_old_bundle(
    database: Database, catalogue: CatalogueFile, bundle: RetrievalBundle
) -> None:
    with database.connect() as connection:
        store = CatalogueBundleStore(connection)
        store.import_bundle(catalogue, bundle, expected_current=None, expected_bundle=None)
        changed = catalogue.model_copy(deep=True)
        changed.products[0].price.amount = "12.34"
        store.catalogues.import_catalogue(changed, expected_current=bundle.catalogue_snapshot)
        with pytest.raises(CatalogueStoreError, match="CURRENT_BUNDLE_MISMATCH"):
            store.current()


def test_real_80_product_bundle_is_importable_without_new_model_calls(database: Database) -> None:
    from roomcraft_api.catalogue_store import read_catalogue_file

    root = Path(__file__).resolve().parents[2] / "data/catalogue"
    catalogue = read_catalogue_file(root / "expanded-beta-catalogue.json")
    bundle = read_bundle(
        catalogue, root / "picks-media.json", root / "expanded-image-vectors-2026-11-30.json"
    )
    assert len(catalogue.products) == len(bundle.media.products) == len(bundle.vectors) == 80
    assert len(bundle.media.variant_groups) == 21
    with database.connect() as connection:
        store = CatalogueBundleStore(connection)
        store.import_bundle(catalogue, bundle, expected_current=None, expected_bundle=None)
        assert store.current() == (catalogue, bundle)


def test_profile_publication_preserves_legacy_bundle_and_supports_rollback(
    database: Database, catalogue: CatalogueFile, bundle: RetrievalBundle
) -> None:
    from roomcraft_api.embedding_profiles import PROFILE_RECIPE_ID, product_embedding_input

    product = catalogue.products[0]
    enriched = bundle.model_copy(deep=True)
    enriched.space.recipe_id = PROFILE_RECIPE_ID
    enriched.vectors = {
        product.id: EmbeddingVector(
            space=enriched.space,
            input_kind="image_text",
            product_input=product_embedding_input(product, bundle.media.products[0]),
            source_hash=product_embedding_input(product, bundle.media.products[0]).source_hash,
            values=[0.0, 1.0],
            created_at=NOW,
        )
    }
    with database.connect() as connection:
        store = CatalogueBundleStore(connection)
        legacy_id = store.import_bundle(
            catalogue, bundle, expected_current=None, expected_bundle=None
        )
        profile_id = store.import_bundle(
            catalogue,
            enriched,
            expected_current=bundle.catalogue_snapshot,
            expected_bundle=legacy_id,
        )
        assert profile_id != legacy_id and store.current()[1] == enriched
        assert store.load(legacy_id)[1] == bundle
        assert "product_input" not in store.load(legacy_id)[1].vectors[product.id].model_dump()
        store.import_bundle(
            catalogue,
            bundle,
            expected_current=bundle.catalogue_snapshot,
            expected_bundle=profile_id,
        )
        assert store.current()[1] == bundle and store.load(profile_id)[1] == enriched
