"""Trusted operator import of catalogue, exact media and existing image vectors.

Source files remain reproducible evidence. Runtime retrieval loads this immutable bundle
from PostgreSQL; neither an agent nor a public request can supply or approve it.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import psycopg
from psycopg.types.json import Jsonb
from pydantic import Field, ValidationError

from roomcraft_schema import CatalogueFile, CatalogueMedia, EmbeddingSpace, EmbeddingVector
from roomcraft_schema.common import Id, StrictModel
from roomcraft_schema.embeddings import ContentHash

from .catalogue import catalogue_snapshot_id
from .catalogue_media import CatalogueMediaIndex
from .catalogue_store import (
    CatalogueStore,
    CatalogueStoreError,
    ConcurrentCatalogueUpdate,
    _validate_id,
    read_catalogue_file,
)
from .config import get_settings
from .embedding_profiles import product_vector_issue
from .embeddings import content_hash

MAX_BUNDLE_BYTES = 16_000_000


class RetrievalBundle(StrictModel):
    """Private database/import shape; public room and product contracts stay shared."""

    catalogue_snapshot: ContentHash
    media: CatalogueMedia
    space: EmbeddingSpace
    vectors: dict[Id, EmbeddingVector] = Field(max_length=500)

    def validate_against(self, catalogue: CatalogueFile) -> None:
        """Require exact catalogue/media/product/image/model identity before publication."""
        if self.catalogue_snapshot != catalogue_snapshot_id(catalogue):
            raise CatalogueStoreError("BUNDLE_CATALOGUE_MISMATCH")
        CatalogueMediaIndex(catalogue, self.media)
        products = {product.id: product for product in catalogue.products}
        media = {record.product_id: record for record in self.media.products}
        for product_id, vector in self.vectors.items():
            product = products.get(product_id)
            if product is None or (
                product_vector_issue(product, vector, self.space, media.get(product_id)) is not None
            ):
                raise CatalogueStoreError("BUNDLE_VECTOR_MISMATCH")

    def require_alternative(
        self, catalogue: CatalogueFile, active: RetrievalBundle, expected_space: EmbeddingSpace
    ) -> None:
        """A different index may replace vectors only, never catalogue or media facts."""
        if (
            self.catalogue_snapshot != active.catalogue_snapshot
            or self.media != active.media
            or self.space != expected_space
            or self.vectors.keys() != {product.id for product in catalogue.products}
        ):
            raise CatalogueStoreError("INCOMPATIBLE_RETRIEVAL_BUNDLE")

    @property
    def id(self) -> str:
        """Identity includes media rights/variants and vector provenance, not only prices."""
        raw = json.dumps(self.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
        return content_hash(raw.encode("utf-8"))


class CatalogueBundleStore:
    def __init__(self, connection: psycopg.Connection) -> None:
        self.connection = connection
        self.catalogues = CatalogueStore(connection)

    def load(self, bundle_id: str) -> tuple[CatalogueFile, RetrievalBundle]:
        """Reload and validate stored bytes instead of trusting a matching primary key."""
        _validate_id(bundle_id)
        row = self.connection.execute(
            "SELECT catalogue_snapshot, payload FROM catalogue_retrieval_bundles "
            "WHERE bundle_id=%s",
            (bundle_id,),
        ).fetchone()
        if row is None:
            raise CatalogueStoreError("BUNDLE_NOT_FOUND")
        try:
            bundle = RetrievalBundle.model_validate(row[1])
            catalogue = self.catalogues.load(row[0])
            bundle.validate_against(catalogue)
        except (ValidationError, ValueError):
            raise CatalogueStoreError("CORRUPT_BUNDLE") from None
        if bundle.id != bundle_id or bundle.catalogue_snapshot != row[0]:
            raise CatalogueStoreError("BUNDLE_HASH_MISMATCH")
        return catalogue, bundle

    def current(self) -> tuple[CatalogueFile, RetrievalBundle]:
        """Read catalogue and bundle pointers together; missing/mixed data fails closed."""
        row = self.connection.execute(
            "SELECT snapshot_id, bundle_id FROM catalogue_head WHERE singleton=TRUE"
        ).fetchone()
        if row is None or row[0] is None:
            raise CatalogueStoreError("EMPTY_CATALOGUE")
        if row[1] is None:
            raise CatalogueStoreError("MISSING_RETRIEVAL_BUNDLE")
        catalogue, bundle = self.load(row[1])
        if bundle.catalogue_snapshot != row[0]:
            raise CatalogueStoreError("CURRENT_BUNDLE_MISMATCH")
        return catalogue, bundle

    def _insert(self, bundle: RetrievalBundle) -> str:
        bundle_id = bundle.id
        self.connection.execute(
            """INSERT INTO catalogue_retrieval_bundles
               (bundle_id, catalogue_snapshot, payload) VALUES (%s,%s,%s)
               ON CONFLICT (bundle_id) DO NOTHING""",
            (bundle_id, bundle.catalogue_snapshot, Jsonb(bundle.model_dump(mode="json"))),
        )
        self.load(bundle_id)
        return bundle_id

    def stage_bundle(
        self, bundle: RetrievalBundle, *, expected_bundle: str, expected_space: EmbeddingSpace
    ) -> str:
        """Insert an inactive alternative for the current publication without moving its head."""
        _validate_id(expected_bundle)
        bundle = RetrievalBundle.model_validate(bundle.model_dump())
        if len(bundle.model_dump_json().encode("utf-8")) > MAX_BUNDLE_BYTES:
            raise CatalogueStoreError("BUNDLE_TOO_LARGE")
        with self.connection.transaction():
            row = self.connection.execute(
                "SELECT bundle_id FROM catalogue_head WHERE singleton=TRUE FOR SHARE"
            ).fetchone()
            if row is None or row[0] != expected_bundle:
                raise ConcurrentCatalogueUpdate("CURRENT_BUNDLE_CHANGED")
            catalogue, active = self.current()
            bundle.require_alternative(catalogue, active, expected_space)
            bundle.validate_against(catalogue)
            return self._insert(bundle)

    def import_bundle(
        self,
        catalogue: CatalogueFile,
        bundle: RetrievalBundle,
        *,
        expected_current: str | None,
        expected_bundle: str | None,
    ) -> str:
        """Publish the complete bundle and pointer atomically, retaining prior versions."""
        catalogue = CatalogueFile.model_validate(catalogue.model_dump())
        bundle = RetrievalBundle.model_validate(bundle.model_dump())
        if bundle.space.provider == "bedrock":
            raise CatalogueStoreError("BEDROCK_REQUIRES_STAGING")
        bundle.validate_against(catalogue)
        if len(bundle.model_dump_json().encode("utf-8")) > MAX_BUNDLE_BYTES:
            raise CatalogueStoreError("BUNDLE_TOO_LARGE")
        if expected_bundle is not None:
            _validate_id(expected_bundle)
        with self.connection.transaction():
            row = self.connection.execute(
                "SELECT bundle_id FROM catalogue_head WHERE singleton=TRUE FOR UPDATE"
            ).fetchone()
            if row is None:
                raise CatalogueStoreError("MISSING_CATALOGUE_HEAD")
            if row[0] != bundle.id and row[0] != expected_bundle:
                raise ConcurrentCatalogueUpdate("CURRENT_BUNDLE_CHANGED")
            self.catalogues.import_catalogue(catalogue, expected_current=expected_current)
            self._insert(bundle)
            self.connection.execute(
                """UPDATE catalogue_head SET bundle_id=%s, updated_at=CURRENT_TIMESTAMP
                   WHERE singleton=TRUE AND bundle_id IS DISTINCT FROM %s""",
                (bundle.id, bundle.id),
            )
        return bundle.id


def _read_json(path: Path) -> dict:
    if path.is_symlink() or not path.is_file():
        raise CatalogueStoreError("INVALID_BUNDLE_FILE")
    with path.open("rb") as handle:
        raw = handle.read(MAX_BUNDLE_BYTES + 1)
    if len(raw) > MAX_BUNDLE_BYTES:
        raise CatalogueStoreError("BUNDLE_TOO_LARGE")
    return json.loads(raw)


def read_bundle(catalogue: CatalogueFile, media_path: Path, vectors_path: Path) -> RetrievalBundle:
    """Accept original Gemini exports or explicit Bedrock sidecars. Ignore legacy CLIP data."""
    media = CatalogueMedia.model_validate(_read_json(media_path))
    export = _read_json(vectors_path)
    records = export["products"]
    ids = [record["product_id"] for record in records]
    if len(ids) != len(set(ids)):
        raise CatalogueStoreError("DUPLICATE_VECTOR_PRODUCT")
    snapshot = catalogue_snapshot_id(catalogue)
    if export["catalogue_snapshot_id"] != snapshot:
        raise CatalogueStoreError("VECTOR_EXPORT_CATALOGUE_MISMATCH")
    legacy = "gemini_space" in export
    if legacy == ("space" in export) or any(
        ("gemini" in row) != legacy or ("vector" in row) == legacy for row in records
    ):
        raise CatalogueStoreError("AMBIGUOUS_VECTOR_EXPORT")
    space = EmbeddingSpace.model_validate(export["gemini_space" if legacy else "space"])
    if (space.provider == "google") != legacy:
        raise CatalogueStoreError("VECTOR_EXPORT_PROVIDER_MISMATCH")
    key = "gemini" if legacy else "vector"
    bundle = RetrievalBundle(
        catalogue_snapshot=snapshot,
        media=media,
        space=space,
        vectors={r["product_id"]: EmbeddingVector.model_validate(r[key]) for r in records},
    )
    bundle.validate_against(catalogue)
    return bundle


def rebind_bundle(
    catalogue: CatalogueFile, previous_catalogue: CatalogueFile, previous: RetrievalBundle
) -> RetrievalBundle:
    """Reuse unchanged media/vector evidence against newly reviewed catalogue facts.

    This changes snapshot bindings only, never observations, rights or embedding inputs.
    Only price, availability and product approval may change; structural/configuration,
    product-set, policy and delivery changes require new sidecars and full review.
    Publication still requires both expected pointers.
    """
    previous = RetrievalBundle.model_validate(previous.model_dump())
    catalogue = CatalogueFile.model_validate(catalogue.model_dump())
    previous_catalogue = CatalogueFile.model_validate(previous_catalogue.model_dump())
    previous.validate_against(previous_catalogue)
    if catalogue.model_dump(exclude={"products"}) != previous_catalogue.model_dump(
        exclude={"products"}
    ):
        raise CatalogueStoreError("REBIND_NONCOMMERCIAL_CHANGE")

    def retained_products(value: CatalogueFile) -> dict:
        return {
            product.id: product.model_dump(exclude={"price", "availability", "approval"})
            for product in value.products
        }

    if retained_products(catalogue) != retained_products(previous_catalogue):
        raise CatalogueStoreError("REBIND_NONCOMMERCIAL_CHANGE")
    snapshot = catalogue_snapshot_id(catalogue)
    media = previous.media.model_copy(deep=True)
    media.catalogue_snapshot = snapshot
    rebound = RetrievalBundle(
        catalogue_snapshot=snapshot, media=media, space=previous.space, vectors=previous.vectors
    )
    rebound.validate_against(catalogue)
    return rebound


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalogue", type=Path)
    parser.add_argument("--media", type=Path)
    parser.add_argument("--vectors", type=Path)
    parser.add_argument("--stage", action="store_true", help="Insert an inactive Bedrock bundle")
    parser.add_argument(
        "--rebind-from-bundle",
        action="store_true",
        help="Reuse unchanged evidence from --expected-bundle; no source fetch/model call",
    )
    parser.add_argument("--expected-current", required=True, help="snapshot ID or none")
    parser.add_argument("--expected-bundle", required=True, help="bundle ID or none")
    args = parser.parse_args()
    if args.stage and (
        args.rebind_from_bundle or "none" in (args.expected_current, args.expected_bundle)
    ):
        parser.error("staging requires both current IDs and an explicit vector file")
    if args.rebind_from_bundle:
        if args.media or args.vectors or "none" in (args.expected_current, args.expected_bundle):
            parser.error("rebind needs existing expected IDs and cannot accept media/vector files")
    elif args.media is None or args.vectors is None:
        parser.error("supply both --media and --vectors, or --rebind-from-bundle")
    try:
        catalogue = read_catalogue_file(args.catalogue)
        bundle = (
            None if args.rebind_from_bundle else read_bundle(catalogue, args.media, args.vectors)
        )
        settings = get_settings()
        with psycopg.connect(settings.database_url_unpooled or settings.database_url) as connection:
            store = CatalogueBundleStore(connection)
            if args.rebind_from_bundle:
                previous_catalogue, previous = store.load(args.expected_bundle)
                if previous.catalogue_snapshot != args.expected_current:
                    raise CatalogueStoreError("BUNDLE_CATALOGUE_MISMATCH")
                bundle = rebind_bundle(catalogue, previous_catalogue, previous)
            assert bundle is not None
            if args.stage:
                if args.expected_current != bundle.catalogue_snapshot:
                    raise CatalogueStoreError("BUNDLE_CATALOGUE_MISMATCH")
                bundle_id = store.stage_bundle(
                    bundle,
                    expected_bundle=args.expected_bundle,
                    expected_space=settings.bedrock_embedding_space(),
                )
            else:
                bundle_id = store.import_bundle(
                    catalogue,
                    bundle,
                    expected_current=None
                    if args.expected_current == "none"
                    else args.expected_current,
                    expected_bundle=None
                    if args.expected_bundle == "none"
                    else args.expected_bundle,
                )
        print(
            json.dumps(
                {
                    "status": "staged" if args.stage else "imported",
                    "catalogue_snapshot": bundle.catalogue_snapshot,
                    "bundle_id": bundle_id,
                    "products": len(catalogue.products),
                    "media": len(bundle.media.products),
                    "vectors": len(bundle.vectors),
                }
            )
        )
        return 0
    except (OSError, ValueError, KeyError, CatalogueStoreError, psycopg.Error) as exc:
        print(json.dumps({"status": "error", "code": type(exc).__name__}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
