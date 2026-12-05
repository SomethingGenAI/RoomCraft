"""Trusted local/admin catalogue import and exact snapshot reads using existing PostgreSQL.

No public endpoint or agent tool accepts catalogue files, policies or approval assertions.
Import preserves ineligible research candidates; it neither approves them nor proves freshness.
"""

from __future__ import annotations

import argparse
import json
import re
from datetime import UTC, datetime
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb
from pydantic import ValidationError

from roomcraft_schema.catalogue import BedAccessProfile, CatalogueFile, CatalogueValidation
from roomcraft_schema.commerce import FulfilmentMode

from .catalogue import catalogue_snapshot_id, validate_catalogue
from .config import get_settings

MAX_CATALOGUE_BYTES = 8_000_000


class CatalogueStoreError(Exception):
    """Sanitized error: no SQL connection strings, product prose or credentials."""


class ConcurrentCatalogueUpdate(CatalogueStoreError):
    """Another import changed the current snapshot; inspect it before replacing it."""


def _validate_id(value: str) -> None:
    if not isinstance(value, str) or re.fullmatch(r"sha256:[0-9a-f]{64}", value) is None:
        raise CatalogueStoreError("INVALID_SNAPSHOT_ID")


def read_catalogue_file(path: Path) -> CatalogueFile:
    """Read a bounded source file through the shared schema; never infer missing facts."""
    with path.open("rb") as handle:
        raw = handle.read(MAX_CATALOGUE_BYTES + 1)
    if len(raw) > MAX_CATALOGUE_BYTES:
        raise CatalogueStoreError("CATALOGUE_TOO_LARGE")
    return CatalogueFile.model_validate_json(raw)


class CatalogueStore:
    """Connection-scoped store; caller owns connection lifetime and outer transactions."""

    def __init__(self, connection: psycopg.Connection) -> None:
        self.connection = connection

    def load(self, snapshot_id: str) -> CatalogueFile:
        """Load exact historical facts. Call assess_current for current request eligibility."""
        _validate_id(snapshot_id)
        row = self.connection.execute(
            "SELECT payload FROM catalogue_snapshots WHERE snapshot_id = %s", (snapshot_id,)
        ).fetchone()
        if row is None:
            raise CatalogueStoreError("SNAPSHOT_NOT_FOUND")
        try:
            catalogue = CatalogueFile.model_validate(row[0])
        except ValidationError:
            raise CatalogueStoreError("CORRUPT_SNAPSHOT") from None
        if catalogue_snapshot_id(catalogue) != snapshot_id:
            raise CatalogueStoreError("SNAPSHOT_HASH_MISMATCH")
        return catalogue

    def current_id(self) -> str | None:
        row = self.connection.execute(
            "SELECT snapshot_id FROM catalogue_head WHERE singleton = TRUE"
        ).fetchone()
        if row is None:
            raise CatalogueStoreError("MISSING_CATALOGUE_HEAD")
        return row[0]

    def import_catalogue(self, catalogue: CatalogueFile, *, expected_current: str | None) -> str:
        """Atomic, idempotent import with lost-update protection; retain all prior snapshots.

        A repeated import of the already-current content succeeds even if its original
        expected pointer was older. Different content requires the exact current pointer.
        This method never modifies approval assertions supplied by the trusted operator.
        """
        if expected_current is not None:
            _validate_id(expected_current)
        catalogue = CatalogueFile.model_validate(catalogue.model_dump())
        if len(catalogue.model_dump_json().encode()) > MAX_CATALOGUE_BYTES:
            raise CatalogueStoreError("CATALOGUE_TOO_LARGE")
        snapshot_id = catalogue_snapshot_id(catalogue)
        with self.connection.transaction():
            row = self.connection.execute(
                "SELECT snapshot_id FROM catalogue_head WHERE singleton = TRUE FOR UPDATE"
            ).fetchone()
            if row is None:
                raise CatalogueStoreError("MISSING_CATALOGUE_HEAD")
            current = row[0]
            if current != snapshot_id and current != expected_current:
                raise ConcurrentCatalogueUpdate("CURRENT_SNAPSHOT_CHANGED")
            self.connection.execute(
                """INSERT INTO catalogue_snapshots (snapshot_id, payload) VALUES (%s, %s)
                   ON CONFLICT (snapshot_id) DO NOTHING""",
                (snapshot_id, Jsonb(catalogue.model_dump(mode="json"))),
            )
            # Do not trust an existing row merely because its primary key matched.
            self.load(snapshot_id)
            if current != snapshot_id:
                self.connection.execute(
                    """UPDATE catalogue_head SET snapshot_id = %s, updated_at = CURRENT_TIMESTAMP
                       WHERE singleton = TRUE""",
                    (snapshot_id,),
                )
        return snapshot_id

    def assess_current(
        self,
        *,
        postal_code: str,
        as_of: datetime | None = None,
        bed_access_profile: BedAccessProfile = "catalogue_default",
        fulfilment_mode: FulfilmentMode = "delivery",
        pickup_store_id: str | None = None,
    ) -> tuple[CatalogueFile, CatalogueValidation]:
        """Revalidate the selected snapshot at request time, including freshness/destination."""
        snapshot_id = self.current_id()
        if snapshot_id is None:
            raise CatalogueStoreError("EMPTY_CATALOGUE")
        catalogue = self.load(snapshot_id)
        assessment = validate_catalogue(
            catalogue,
            postal_code=postal_code,
            as_of=as_of or datetime.now(UTC),
            bed_access_profile=bed_access_profile,
            fulfilment_mode=fulfilment_mode,
            pickup_store_id=pickup_store_id,
        )
        return catalogue, assessment


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    importer = commands.add_parser("import")
    importer.add_argument("file", type=Path)
    importer.add_argument(
        "--expected-current",
        required=True,
        help="Current sha256:... ID, or 'none' for first import",
    )
    commands.add_parser("current")
    export = commands.add_parser("export")
    export.add_argument("snapshot_id")
    assess = commands.add_parser("assess")
    assess.add_argument("--postal-code", required=True)
    args = parser.parse_args()
    try:
        # Validate local input before opening the database. Credentials never enter CLI output.
        catalogue = read_catalogue_file(args.file) if args.command == "import" else None
        with psycopg.connect(
            get_settings().database_url, autocommit=True, connect_timeout=5
        ) as connection:
            store = CatalogueStore(connection)
            if args.command == "import":
                snapshot_id = store.import_catalogue(
                    catalogue,
                    expected_current=None
                    if args.expected_current == "none"
                    else args.expected_current,
                )
                print(json.dumps({"snapshot_id": snapshot_id, "products": len(catalogue.products)}))
            elif args.command == "current":
                print(json.dumps({"snapshot_id": store.current_id()}))
            elif args.command == "export":
                print(store.load(args.snapshot_id).model_dump_json(indent=2))
            else:
                _, assessment = store.assess_current(postal_code=args.postal_code)
                print(assessment.model_dump_json(indent=2))
                return 0 if all(p.eligible for p in assessment.assessments) else 1
        return 0
    except (CatalogueStoreError, ValidationError, OSError, psycopg.Error) as exc:
        code = str(exc) if isinstance(exc, CatalogueStoreError) else type(exc).__name__
        print(json.dumps({"status": "error", "code": code}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
