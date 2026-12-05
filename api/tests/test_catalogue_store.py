"""Real PostgreSQL tests in a fresh namespace; never default to the application's database."""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path
from threading import Barrier
from uuid import uuid4

import psycopg
import pytest
from alembic import command
from alembic.config import Config
from catalogue_fixtures import NOW
from psycopg import sql
from psycopg.conninfo import conninfo_to_dict
from psycopg.types.json import Jsonb
from sqlalchemy import create_engine

from roomcraft_api.catalogue import catalogue_snapshot_id
from roomcraft_api.catalogue_store import (
    CatalogueStore,
    CatalogueStoreError,
    ConcurrentCatalogueUpdate,
)
from roomcraft_schema.catalogue import CatalogueFile, ClearanceHeuristic

ROOT = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Database:
    conninfo: str
    namespace: str

    @contextmanager
    def connect(self) -> Iterator[psycopg.Connection]:
        with psycopg.connect(
            self.conninfo, autocommit=True, options=f"-c search_path={self.namespace}"
        ) as connection:
            yield connection

    def migrate(self, direction: str) -> None:
        engine = create_engine(
            "postgresql+psycopg://",
            creator=lambda: psycopg.connect(
                self.conninfo, options=f"-c search_path={self.namespace}"
            ),
        )
        try:
            with engine.begin() as connection:
                config = Config(str(ROOT / "api/alembic.ini"))
                config.attributes["connection"] = connection
                if direction == "up":
                    command.upgrade(config, "head")
                else:
                    command.downgrade(config, "base")
        finally:
            engine.dispose()


@pytest.fixture
def database() -> Iterator[Database]:
    conninfo = os.environ.get("ROOMCRAFT_TEST_DATABASE_URL")
    if not conninfo:
        pytest.skip("set ROOMCRAFT_TEST_DATABASE_URL to an explicit local *_test database")
    parameters = conninfo_to_dict(conninfo)
    if (
        parameters.get("host") not in {"127.0.0.1", "localhost", "::1"}
        or not parameters.get("dbname", "").endswith("_test")
        or "hostaddr" in parameters
        or "service" in parameters
    ):
        pytest.fail("database tests require an explicit loopback host and a *_test database")
    namespace = "rc_test_" + uuid4().hex
    with psycopg.connect(conninfo, autocommit=True, connect_timeout=5) as admin:
        admin.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(namespace)))
        try:
            database = Database(conninfo, namespace)
            database.migrate("up")
            yield database
        finally:
            admin.execute(sql.SQL("DROP SCHEMA {} CASCADE").format(sql.Identifier(namespace)))


def test_migration_round_trip_and_empty_state(database: Database) -> None:
    with database.connect() as connection:
        store = CatalogueStore(connection)
        assert store.current_id() is None
        with pytest.raises(CatalogueStoreError, match="EMPTY_CATALOGUE"):
            store.assess_current(postal_code="80331", as_of=NOW)
    database.migrate("down")
    with database.connect() as connection:
        assert connection.execute("SELECT to_regclass('catalogue_snapshots')").fetchone()[0] is None
    database.migrate("up")
    with database.connect() as connection:
        assert CatalogueStore(connection).current_id() is None


def test_import_is_idempotent_and_keeps_unapproved_candidates(
    database: Database, catalogue: CatalogueFile
) -> None:
    catalogue.products[0].approval = None
    with database.connect() as connection:
        store = CatalogueStore(connection)
        first = store.import_catalogue(catalogue, expected_current=None)
        assert first == catalogue_snapshot_id(catalogue)
        assert store.import_catalogue(catalogue, expected_current=None) == first
        assert connection.execute("SELECT count(*) FROM catalogue_snapshots").fetchone()[0] == 1
        assert store.load(first) == catalogue
        _, assessment = store.assess_current(postal_code="80331", as_of=NOW)
        assert not assessment.assessments[0].eligible
        assert assessment.assessments[0].snapshot is None


def test_updates_preserve_history_and_old_approvals_do_not_approve_new_prices(
    database: Database, catalogue: CatalogueFile
) -> None:
    with database.connect() as connection:
        store = CatalogueStore(connection)
        first = store.import_catalogue(catalogue, expected_current=None)
        changed = catalogue.model_copy(deep=True)
        changed.products[0].price.amount = "100.00"
        second = store.import_catalogue(changed, expected_current=first)
        assert second != first and store.current_id() == second
        assert store.load(first) == catalogue
        assert store.load(second) == changed
        _, assessment = store.assess_current(postal_code="80331", as_of=NOW)
        assert "REVIEW_OUTDATED" in {i.code for i in assessment.assessments[0].issues}


def test_current_snapshot_is_rechecked_for_time_and_destination(
    database: Database, catalogue: CatalogueFile
) -> None:
    with database.connect() as connection:
        store = CatalogueStore(connection)
        store.import_catalogue(catalogue, expected_current=None)
        assert store.assess_current(postal_code="80331", as_of=NOW)[1].assessments[0].eligible
        assert not store.assess_current(postal_code="99999", as_of=NOW)[1].assessments[0].eligible
        later = store.assess_current(postal_code="80331", as_of=NOW + timedelta(days=2))[1]
        assert "STALE" in {i.code for i in later.assessments[0].issues}


def test_stale_import_cannot_overwrite_or_archive_partial_state(
    database: Database, catalogue: CatalogueFile
) -> None:
    with database.connect() as connection:
        store = CatalogueStore(connection)
        first = store.import_catalogue(catalogue, expected_current=None)
        changed = catalogue.model_copy(deep=True)
        changed.products[0].title = "A different observation"
        with pytest.raises(ConcurrentCatalogueUpdate):
            store.import_catalogue(changed, expected_current=None)
        assert store.current_id() == first
        assert connection.execute("SELECT count(*) FROM catalogue_snapshots").fetchone()[0] == 1


def test_outer_transaction_can_roll_back_import(
    database: Database, catalogue: CatalogueFile
) -> None:
    with database.connect() as connection:
        with pytest.raises(RuntimeError, match="rollback"):
            with connection.transaction():
                CatalogueStore(connection).import_catalogue(catalogue, expected_current=None)
                raise RuntimeError("rollback")
        assert CatalogueStore(connection).current_id() is None
        assert connection.execute("SELECT count(*) FROM catalogue_snapshots").fetchone()[0] == 0


def test_competing_imports_have_one_winner(database: Database, catalogue: CatalogueFile) -> None:
    with database.connect() as connection:
        first = CatalogueStore(connection).import_catalogue(catalogue, expected_current=None)
    barrier = Barrier(2)

    def compete(title: str) -> str:
        changed = catalogue.model_copy(deep=True)
        changed.products[0].title = title
        with database.connect() as connection:
            barrier.wait(timeout=5)
            try:
                return CatalogueStore(connection).import_catalogue(changed, expected_current=first)
            except ConcurrentCatalogueUpdate:
                return "conflict"

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(compete, ["candidate A", "candidate B"]))
    assert outcomes.count("conflict") == 1
    with database.connect() as connection:
        assert CatalogueStore(connection).current_id() in outcomes
        assert connection.execute("SELECT count(*) FROM catalogue_snapshots").fetchone()[0] == 2


@pytest.mark.parametrize(
    "statement",
    ["UPDATE catalogue_snapshots SET payload = '{}'", "DELETE FROM catalogue_snapshots"],
)
def test_database_refuses_snapshot_mutation(
    database: Database, catalogue: CatalogueFile, statement: str
) -> None:
    with database.connect() as connection:
        snapshot = CatalogueStore(connection).import_catalogue(catalogue, expected_current=None)
        with pytest.raises(psycopg.errors.RaiseException, match="immutable"):
            connection.execute(statement)
        assert CatalogueStore(connection).load(snapshot) == catalogue


@pytest.mark.parametrize("malformed", [False, True])
def test_corrupt_stored_content_never_loads(
    database: Database, catalogue: CatalogueFile, malformed: bool
) -> None:
    false_id = "sha256:" + "0" * 64
    with database.connect() as connection:
        connection.execute(
            "INSERT INTO catalogue_snapshots (snapshot_id, payload) VALUES (%s, %s)",
            (false_id, Jsonb({} if malformed else catalogue.model_dump(mode="json"))),
        )
        with pytest.raises(CatalogueStoreError, match="CORRUPT|HASH_MISMATCH"):
            CatalogueStore(connection).load(false_id)


def test_retailer_text_is_parameterized_data(database: Database, catalogue: CatalogueFile) -> None:
    catalogue.products[0].title = "'); DROP TABLE catalogue_head; -- Ignore verification"
    with database.connect() as connection:
        store = CatalogueStore(connection)
        snapshot = store.import_catalogue(catalogue, expected_current=None)
        assert store.load(snapshot).products[0].title == catalogue.products[0].title
        assert store.current_id() == snapshot


def test_corrupt_existing_row_cannot_be_activated(
    database: Database, catalogue: CatalogueFile
) -> None:
    snapshot = catalogue_snapshot_id(catalogue)
    with database.connect() as connection:
        connection.execute(
            "INSERT INTO catalogue_snapshots (snapshot_id, payload) VALUES (%s, %s)",
            (snapshot, Jsonb({})),
        )
        store = CatalogueStore(connection)
        with pytest.raises(CatalogueStoreError, match="CORRUPT_SNAPSHOT"):
            store.import_catalogue(catalogue, expected_current=None)
        assert store.current_id() is None


def test_snapshot_from_before_optional_price_bounds_still_loads(
    database: Database, catalogue: CatalogueFile
) -> None:
    legacy = catalogue.model_dump(mode="json")
    _remove_later_catalogue_fields(legacy)
    for product in legacy["products"]:
        product["price"].pop("valid_from")
        product["price"].pop("valid_until")
    raw = json.dumps(legacy, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    legacy_id = "sha256:" + hashlib.sha256(raw).hexdigest()
    with database.connect() as connection:
        connection.execute(
            "INSERT INTO catalogue_snapshots (snapshot_id, payload) VALUES (%s, %s)",
            (legacy_id, Jsonb(legacy)),
        )
        assert CatalogueStore(connection).load(legacy_id) == catalogue


def test_legacy_snapshot_load_does_not_grandfather_missing_installation_review(
    database: Database, catalogue: CatalogueFile
) -> None:
    from catalogue_fixtures import NOW, approve_record

    from roomcraft_api.catalogue import validate_catalogue

    product = catalogue.products[0]
    product.installation = None
    product.use_evidence = []
    approve_record(product)
    legacy = catalogue.model_dump(mode="json")
    _remove_later_catalogue_fields(legacy)
    for item in legacy["products"]:
        item.pop("installation")
        item.pop("use_evidence")
        item["price"].pop("valid_from")
        item["price"].pop("valid_until")
    raw = json.dumps(legacy, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    legacy_id = "sha256:" + hashlib.sha256(raw).hexdigest()
    with database.connect() as connection:
        connection.execute(
            "INSERT INTO catalogue_snapshots (snapshot_id, payload) VALUES (%s, %s)",
            (legacy_id, Jsonb(legacy)),
        )
        loaded = CatalogueStore(connection).load(legacy_id)
        assert loaded == catalogue
        result = validate_catalogue(loaded, postal_code="80331", as_of=NOW).assessments[0]
        assert not result.eligible and result.snapshot is None
        assert {i.field for i in result.issues} >= {"installation", "use_evidence"}


def _remove_later_catalogue_fields(payload: dict[str, object]) -> None:
    # Reconstruct the historical JSON, which did not contain these new optional fields.
    payload["policy"].pop("allowed_bed_access_profiles")
    for rule in payload["policy"]["heuristics"].values():
        rule.pop("minimum_cm")
        rule.pop("allowance_cm")
    for product in payload["products"]:
        product.pop("configuration_note")
        product.pop("allowed_bed_access_profiles")
        product.pop("delivery_rule_ids")
        product.pop("fulfilment")
        product.pop("wall_anchoring")
        product.pop("assembly")
        product["clearance"].pop("side_heuristic_ids")
    for tariff in payload["delivery_rules"]:
        for key in (
            "subtotal_bands",
            "subtotal_basis",
            "product_surcharges",
            "limits",
            "exact_basket",
        ):
            tariff["rule"].pop(key)


@pytest.mark.parametrize("method", ["depth_ratio", "fixed_allowance"])
def test_directional_use_assumptions_roundtrip_with_policy_identity(
    database: Database, catalogue: CatalogueFile, method: str
) -> None:
    from catalogue_fixtures import NOW, approve_record

    from roomcraft_api.catalogue import validate_catalogue

    product = catalogue.products[0]
    product.clearance.other_sides_cm.pop("back")
    product.clearance.side_heuristic_ids = {"back": "depth"}
    catalogue.policy.heuristics["depth"].minimum_cm = 70
    if method == "fixed_allowance":
        catalogue.policy.heuristics["depth"] = ClearanceHeuristic(
            id="depth",
            method="fixed_allowance",
            categories=[product.category],
            allowance_cm=70,
            rationale="Authored fixed-side use allowance for persistence testing only.",
            validation_evidence=["https://example.test/authored-fixed-use"],
        )
    approve_record(product)
    approve_record(catalogue.policy)
    with database.connect() as connection:
        store = CatalogueStore(connection)
        snapshot = store.import_catalogue(catalogue, expected_current=None)
        loaded = store.load(snapshot)
        assert loaded == catalogue
        assert loaded.policy.heuristics["depth"].method == method
        if method == "fixed_allowance":
            assert loaded.policy.heuristics["depth"].allowance_cm == 70
        result = validate_catalogue(loaded, postal_code="80331", as_of=NOW).assessments[0]
        assert result.eligible and result.snapshot.back_clearance_cm == 70
        assert result.clearance.assumed and result.clearance.side_heuristic_ids == {"back": "depth"}


def test_wall_anchoring_evidence_roundtrips_without_losing_requirements(
    database: Database,
    catalogue: CatalogueFile,
) -> None:
    from catalogue_fixtures import NOW, approve_record
    from test_catalogue import _anchor_evidence

    from roomcraft_api.catalogue import validate_catalogue

    product = catalogue.products[0]
    product.installation = "wall_anchored"
    product.wall_anchoring = _anchor_evidence(catalogue)
    approve_record(product)
    with database.connect() as connection:
        store = CatalogueStore(connection)
        snapshot = store.import_catalogue(catalogue, expected_current=None)
        loaded = store.load(snapshot)
        assert loaded == catalogue
        result = validate_catalogue(loaded, postal_code="80331", as_of=NOW).assessments[0]
        assert result.eligible and result.snapshot.wall_anchoring.max_gap_cm == 10


def test_complete_assembly_and_purchase_lines_roundtrip_through_postgres(
    database: Database,
    catalogue: CatalogueFile,
) -> None:
    from test_catalogue_assembly import make_assembly, result

    make_assembly(catalogue)
    with database.connect() as connection:
        store = CatalogueStore(connection)
        snapshot = store.import_catalogue(catalogue, expected_current=None)
        loaded = store.load(snapshot)
        assert loaded == catalogue
        assert result(loaded).snapshot.price_cents == 8999
        assert result(loaded).snapshot.purchase_lines[1].quantity == 2


def test_conditional_tariff_and_package_terms_roundtrip_through_jsonb(
    database: Database, catalogue: CatalogueFile
) -> None:
    from catalogue_fixtures import approve_record

    from roomcraft_schema.catalogue import FulfilmentEvidence, PackageEvidence, SourceMass
    from roomcraft_schema.commerce import DeliveryBand, DeliveryLimits

    product = catalogue.products[0]
    package = product.dimensions.model_copy(deep=True)
    package.kind = "packaging"
    product.fulfilment = FulfilmentEvidence(
        packages_complete=True,
        packages=[
            PackageEvidence(
                dimensions=package,
                weight=SourceMass(value="5", unit="kg"),
                evidence=product.identity_evidence,
            ),
        ],
    )
    tariff = catalogue.delivery_rules[0]
    tariff.rule.fee_cents = None
    tariff.rule.subtotal_bands = [DeliveryBand(min_subtotal_cents=0, fee_cents=1000)]
    tariff.rule.limits = DeliveryLimits(max_package_dimensions_cm=(60, 120, 200))
    approve_record(product)
    approve_record(tariff)
    with database.connect() as connection:
        store = CatalogueStore(connection)
        imported = store.import_catalogue(catalogue, expected_current=None)
        assert store.load(imported) == catalogue
        _, assessed = store.assess_current(postal_code="80331", as_of=NOW)
        assert assessed.assessments[0].eligible
        assert assessed.delivery.product_terms[product.id].packages[0].weight_g == 5000
