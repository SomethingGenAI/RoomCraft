"""Reviewed fact renewals keep the live catalogue and retrieval bundle atomic.

All price/review data here is synthetic; no source approval or provider call is made.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime, tzinfo
from pathlib import Path
from types import SimpleNamespace

import pytest
from catalogue_fixtures import NOW, approve_record
from fastapi.testclient import TestClient
from pydantic import HttpUrl
from test_catalogue_bundle import bundle as bundle
from test_catalogue_store import Database
from test_catalogue_store import database as database

from roomcraft_api import catalogue_bundle, catalogue_routes
from roomcraft_api.catalogue import catalogue_snapshot_id
from roomcraft_api.catalogue_bundle import CatalogueBundleStore, RetrievalBundle, rebind_bundle
from roomcraft_api.catalogue_store import CatalogueStoreError, ConcurrentCatalogueUpdate
from roomcraft_api.config import Settings, get_settings
from roomcraft_api.main import app
from roomcraft_schema import CatalogueFile
from roomcraft_schema.media import PlanFinish, PlanFinishOverride


def renewed(catalogue: CatalogueFile) -> CatalogueFile:
    changed = catalogue.model_copy(deep=True)
    changed.products[0].price.amount = "59.99"
    changed.products[0].price.evidence.observed_at = NOW
    approve_record(changed.products[0])
    changed.products[0].approval.reviewed_at = NOW
    return changed


@pytest.mark.parametrize("with_finish", [False, True])
def test_rebound_price_bundle_is_current_over_http_and_keeps_archived_evidence(
    database: Database,
    catalogue: CatalogueFile,
    bundle: RetrievalBundle,
    monkeypatch: pytest.MonkeyPatch,
    with_finish: bool,
) -> None:
    class FixtureClock(datetime):
        @classmethod
        def now(cls, tz: tzinfo | None = None) -> datetime:
            return NOW

    monkeypatch.setattr(catalogue_routes, "datetime", FixtureClock)
    colours = PlanFinish(frame="#dec199", surface="#aaa59f")
    if with_finish:
        record = bundle.media.products[0]
        record.plan_finish = PlanFinishOverride(
            product_id=record.product_id, source_hash=record.photo.source_hash, colours=colours
        )
    changed = renewed(catalogue)
    before = bundle.model_dump_json()
    rebound = rebind_bundle(changed, catalogue, bundle)
    assert rebound.vectors == bundle.vectors and rebound.space == bundle.space
    assert rebound.media.products == bundle.media.products
    assert bundle.model_dump_json() == before
    assert rebound.media.catalogue_snapshot == catalogue_snapshot_id(changed)
    with database.connect() as connection:
        store = CatalogueBundleStore(connection)
        store.import_bundle(catalogue, bundle, expected_current=None, expected_bundle=None)
        store.import_bundle(
            changed, rebound, expected_current=bundle.catalogue_snapshot, expected_bundle=bundle.id
        )
        assert store.current() == (changed, rebound)
        assert store.load(bundle.id) == (catalogue, bundle)

    def current():
        with database.connect() as connection:
            return CatalogueBundleStore(connection).current()

    app.dependency_overrides[catalogue_routes.get_current_catalogue] = current
    app.dependency_overrides[get_settings] = lambda: Settings(_env_file=None)
    try:
        with TestClient(app) as http:
            response = http.get("/api/catalogue")
        assert response.status_code == 200
        assert response.json()["catalogue_snapshot"] == rebound.catalogue_snapshot
        assert response.json()["bundle_id"] == rebound.id
        assert response.json()["products"][0]["facts"]["merchandise_cents"] == 5999
        assert response.json()["products"][0]["plan_finish"] == (
            colours.model_dump() if with_finish else None
        )
    finally:
        app.dependency_overrides.clear()


@pytest.mark.parametrize("field", ["variant_id", "image_sha256", "image_url"])
def test_changed_image_or_variant_cannot_rebind_old_evidence(
    catalogue: CatalogueFile, bundle: RetrievalBundle, field: str
) -> None:
    changed = renewed(catalogue)
    if field == "image_sha256":
        changed.products[0].image_sha256 = "sha256:" + "f" * 64
    elif field == "image_url":
        changed.products[0].image_url = HttpUrl("https://example.test/changed.jpg")
    else:
        changed.products[0].variant_id = "different"
    with pytest.raises((CatalogueStoreError, ValueError)):
        rebind_bundle(changed, catalogue, bundle)


@pytest.mark.parametrize(
    "field", ["configuration", "dimensions", "product_set", "policy", "delivery"]
)
def test_noncommercial_changes_require_new_sidecars_not_old_media_metadata(
    catalogue: CatalogueFile, bundle: RetrievalBundle, field: str
) -> None:
    changed = renewed(catalogue)
    if field == "configuration":
        changed.products[0].configuration_note = "Changed assembled configuration restriction"
    elif field == "dimensions":
        changed.products[0].dimensions.width.value = "600"
    elif field == "product_set":
        changed.products = []
    elif field == "policy":
        changed.policy.max_price_age_hours += 1
    else:
        changed.delivery_rules[0].rule.fee_cents += 1
    with pytest.raises(CatalogueStoreError, match="REBIND_NONCOMMERCIAL_CHANGE"):
        rebind_bundle(changed, catalogue, bundle)


def test_concurrent_media_update_refuses_stale_renewal_and_retains_both_versions(
    database: Database, catalogue: CatalogueFile, bundle: RetrievalBundle
) -> None:
    with database.connect() as connection:
        store = CatalogueBundleStore(connection)
        store.import_bundle(catalogue, bundle, expected_current=None, expected_bundle=None)
        newer = bundle.model_copy(deep=True)
        newer.media.products[0].alt_text = "New exact-product description"
        store.import_bundle(
            catalogue, newer, expected_current=bundle.catalogue_snapshot, expected_bundle=bundle.id
        )
        changed = renewed(catalogue)
        rebound = rebind_bundle(changed, catalogue, bundle)
        with pytest.raises(ConcurrentCatalogueUpdate):
            store.import_bundle(
                changed,
                rebound,
                expected_current=bundle.catalogue_snapshot,
                expected_bundle=bundle.id,
            )
        assert store.current() == (catalogue, newer)
        assert store.load(bundle.id) == (catalogue, bundle)
        assert connection.execute("SELECT count(*) FROM catalogue_snapshots").fetchone()[0] == 1


def test_failed_bundle_publication_rolls_back_the_catalogue_renewal(
    database: Database,
    catalogue: CatalogueFile,
    bundle: RetrievalBundle,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    with database.connect() as connection:
        store = CatalogueBundleStore(connection)
        store.import_bundle(catalogue, bundle, expected_current=None, expected_bundle=None)
        changed = renewed(catalogue)
        rebound = rebind_bundle(changed, catalogue, bundle)
        original_load = store.load

        def reject_new(bundle_id: str):
            if bundle_id == rebound.id:
                raise CatalogueStoreError("AUTHORED_PUBLICATION_FAILURE")
            return original_load(bundle_id)

        monkeypatch.setattr(store, "load", reject_new)
        with pytest.raises(CatalogueStoreError, match="AUTHORED_PUBLICATION_FAILURE"):
            store.import_bundle(
                changed,
                rebound,
                expected_current=bundle.catalogue_snapshot,
                expected_bundle=bundle.id,
            )
        assert store.current() == (catalogue, bundle)
        assert connection.execute("SELECT count(*) FROM catalogue_snapshots").fetchone()[0] == 1
        assert (
            connection.execute("SELECT count(*) FROM catalogue_retrieval_bundles").fetchone()[0]
            == 1
        )


def test_operator_cli_rebinds_saved_bundle_without_media_files_or_model(
    database: Database,
    catalogue: CatalogueFile,
    bundle: RetrievalBundle,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture,
) -> None:
    with database.connect() as connection:
        CatalogueBundleStore(connection).import_bundle(
            catalogue, bundle, expected_current=None, expected_bundle=None
        )
    path = tmp_path / "reviewed.json"
    changed = renewed(catalogue)
    path.write_text(changed.model_dump_json())
    monkeypatch.setattr(
        catalogue_bundle,
        "get_settings",
        lambda: SimpleNamespace(database_url_unpooled=None, database_url="synthetic_database"),
    )
    original_connect = catalogue_bundle.psycopg.connect

    def connect(conninfo: str, **kwargs: object):
        if conninfo == "synthetic_database":
            return database.connect()
        return original_connect(conninfo, **kwargs)

    monkeypatch.setattr(catalogue_bundle.psycopg, "connect", connect)
    monkeypatch.setattr(
        sys,
        "argv",
        [
            "catalogue_bundle",
            str(path),
            "--rebind-from-bundle",
            "--expected-current",
            bundle.catalogue_snapshot,
            "--expected-bundle",
            bundle.id,
        ],
    )
    assert catalogue_bundle.main() == 0
    result = json.loads(capsys.readouterr().out)
    assert result["catalogue_snapshot"] == catalogue_snapshot_id(changed)
    with database.connect() as connection:
        assert CatalogueBundleStore(connection).current()[0] == changed
