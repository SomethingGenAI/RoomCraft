"""Operator-only product precomputation and registered development comparison.

Uses local source-hash-matched images, one durable allowance and the existing producer,
cache, bundle and scorer. No database promotion, held-out inputs or image publication.
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
import time
from dataclasses import asdict
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from roomcraft_schema import CatalogueMedia, EmbeddingVector

from .api_cost import ApiCostLimit
from .catalogue import validate_catalogue
from .catalogue_bundle import RetrievalBundle, read_bundle
from .catalogue_store import CatalogueStoreError, read_catalogue_file
from .config import get_settings
from .embedding_profiles import (
    ENGLISH_PROFILE_RECIPE_ID,
    PROFILE_RECIPE_ID,
    product_embedding_input,
)
from .embedding_provider import EmbeddingFailure, GeminiEmbeddingProducer
from .embeddings import CatalogueVectorIndex, ImageEmbeddingCache, content_hash
from .operator_cost import OperatorCostLedger
from .profile_dev_comparison import (
    DevQueryRun,
    ProfileDevRun,
    ProfileDevSet,
    score_profile_dev_run,
)


def _read(path: Path, maximum: int = 16_000_000) -> bytes:
    if path.is_symlink() or not path.is_file():
        raise ValueError("input must be a regular file")
    with path.open("rb") as handle:
        raw = handle.read(maximum + 1)
    if len(raw) > maximum:
        raise ValueError("input exceeds its configured byte limit")
    return raw


def _write(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(prefix=".profile-", dir=path.parent)
    temporary = Path(name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(value, handle, sort_keys=True, ensure_ascii=False)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


def execute(args: argparse.Namespace) -> dict:
    recipe_id = getattr(args, "recipe", PROFILE_RECIPE_ID)
    if recipe_id not in {PROFILE_RECIPE_ID, ENGLISH_PROFILE_RECIPE_ID}:
        raise ValueError("unsupported product profile recipe")
    fulfilment_mode = getattr(args, "fulfilment_mode", "delivery")
    if fulfilment_mode not in {"delivery", "self_transport"}:
        raise ValueError("unsupported fulfilment mode")
    settings = get_settings()
    if settings.api_usd_to_eur is None:
        raise ValueError("reviewed currency conversion is required")
    catalogue = read_catalogue_file(args.catalogue)
    media = CatalogueMedia.model_validate_json(_read(args.media))
    legacy = read_bundle(catalogue, args.media, args.image_vectors)
    if (legacy.space.model, legacy.space.model_revision, legacy.space.dimensions) != (
        settings.embedding_model,
        settings.embedding_model_revision,
        settings.embedding_dimensions,
    ):
        raise ValueError("configured producer must match the existing model space")
    dev_bytes = _read(args.dev_set)
    dev_set = ProfileDevSet.model_validate_json(dev_bytes)
    if dev_set.id != args.dev_set_hash or dev_set.catalogue_snapshot != legacy.catalogue_snapshot:
        raise ValueError("development labels must match their registered identity")
    if any(not query.text.strip() for query in dev_set.queries):
        raise ValueError("development query text cannot be empty")
    categories = {p.id: p.category for p in catalogue.products}
    # Validate scorer/version and every labelled ID/category before spending.
    score_profile_dev_run(
        dev_set,
        ProfileDevRun(
            dev_set_hash=dev_set.id,
            catalogue_snapshot=legacy.catalogue_snapshot,
            bundle_id=legacy.id,
            space=legacy.space,
            results=[],
        ),
        dev_set_hash=dev_set.id,
        product_categories=categories,
    )
    image_paths = json.loads(_read(args.image_paths))
    records = {record.product_id: record for record in media.products}
    # Validate every product/document/image before the first paid request.
    paths = {}
    descriptors = {}
    for product in catalogue.products:
        provenance = product_embedding_input(product, records.get(product.id), recipe_id=recipe_id)
        path = Path(image_paths[provenance.image_hash])
        if content_hash(_read(path, settings.embedding_max_image_bytes)) != provenance.image_hash:
            raise ValueError("local image no longer matches the recorded source hash")
        paths[product.id] = path
        descriptors[product.id] = provenance.model_dump(mode="json")
    metadata = {
        "catalogue_snapshot": legacy.catalogue_snapshot,
        "legacy_bundle_id": legacy.id,
        "dev_set_hash": dev_set.id,
        "dev_file_hash": content_hash(dev_bytes),
        "model": settings.embedding_model,
        "model_revision": settings.embedding_model_revision,
        "dimensions": settings.embedding_dimensions,
        "recipe": recipe_id,
        "cap_eur": str(args.cap_eur),
        "usd_to_eur": str(settings.api_usd_to_eur),
        "text_usd_per_million_tokens": str(settings.embedding_text_usd_per_million_tokens),
        "image_usd_per_million_tokens": str(settings.embedding_image_usd_per_million_tokens),
        "timeout_s": settings.embedding_timeout_s,
        "retries": settings.embedding_max_retries,
        "reservation_tokens": settings.embedding_reservation_tokens,
        "max_requests": settings.embedding_max_requests,
        "postal_code": args.postal_code,
        "fulfilment_mode": fulfilment_mode,
    }
    args.output.mkdir(parents=True, exist_ok=True)
    registration = args.output / "registration.json"
    if registration.exists() and json.loads(_read(registration)) != metadata:
        raise ValueError("registered run inputs/configuration cannot be overwritten")
    _write(registration, metadata)
    _write(args.output / "descriptors.json", descriptors)
    receipts_path = args.output / "receipts.json"
    receipts = json.loads(_read(receipts_path)) if receipts_path.exists() else []
    cache = ImageEmbeddingCache(args.cache)
    vectors: dict[str, EmbeddingVector] = {}

    def retain(producer: GeminiEmbeddingProducer, start: int, key: str) -> None:
        receipts.extend({"operation": key, **asdict(call)} for call in producer.calls[start:])
        _write(receipts_path, receipts)

    with OperatorCostLedger(
        args.ledger, args.cap_eur, usd_to_eur=settings.api_usd_to_eur
    ) as ledger:
        with GeminiEmbeddingProducer(
            settings, cache, ledger=ledger, recipe_id=recipe_id
        ) as producer:
            for product in catalogue.products[: args.product_limit]:
                start = len(producer.calls)
                try:
                    vectors[product.id] = producer.embed_product(
                        _read(paths[product.id], settings.embedding_max_image_bytes),
                        product,
                        records.get(product.id),
                    )
                finally:
                    retain(producer, start, product.id)
                print(
                    json.dumps(
                        {
                            "products_prepared": len(vectors),
                            "total_products": len(catalogue.products),
                        }
                    ),
                    flush=True,
                )
            if len(vectors) != len(catalogue.products):
                return {
                    "status": "partial_precomputation",
                    "products": len(vectors),
                    "accounted_eur": str(ledger.accounted_eur),
                }
            enriched = RetrievalBundle(
                catalogue_snapshot=legacy.catalogue_snapshot,
                media=media,
                space=producer.space,
                vectors=vectors,
            )
            enriched.validate_against(catalogue)
            _write(
                args.output / "profile-vectors.json",
                {
                    "catalogue_snapshot_id": legacy.catalogue_snapshot,
                    "gemini_space": producer.space.model_dump(),
                    "products": [
                        {"product_id": key, "gemini": vector.model_dump(mode="json")}
                        for key, vector in vectors.items()
                    ],
                },
            )
            now = datetime.now(UTC)
            validation = validate_catalogue(
                catalogue, as_of=now, postal_code=args.postal_code, fulfilment_mode=fulfilment_mode
            )

            def compare(bundle: RetrievalBundle, query_producer: GeminiEmbeddingProducer) -> dict:
                index = CatalogueVectorIndex(
                    catalogue, validation, bundle.space, bundle.vectors, media=records
                )
                results = []
                for query in dev_set.queries:
                    started = time.monotonic()
                    before = query_producer.accounted_usd
                    start = len(query_producer.calls)
                    ranked = []
                    status = "ok"
                    try:
                        vector = query_producer.embed_text(query.text)
                        ranked = [
                            hit.product_id for hit in index.rank(vector, limit=dev_set.k).hits
                        ]
                    except EmbeddingFailure as exc:
                        status = exc.code
                    finally:
                        retain(query_producer, start, bundle.space.recipe_id + ":" + query.id)
                    results.append(
                        DevQueryRun(
                            query_id=query.id,
                            ranked_product_ids=ranked,
                            status=status,
                            elapsed_s=float(time.monotonic() - started),
                            accounted_usd=float(query_producer.accounted_usd - before),
                        )
                    )
                    # Retain completed development evidence if a later call is interrupted.
                    partial = ProfileDevRun(
                        dev_set_hash=dev_set.id,
                        catalogue_snapshot=legacy.catalogue_snapshot,
                        bundle_id=bundle.id,
                        space=bundle.space,
                        results=results,
                    )
                    _write(
                        args.output / (bundle.space.recipe_id + "-run.json"),
                        partial.model_dump(mode="json"),
                    )
                    print(
                        json.dumps(
                            {"recipe": bundle.space.recipe_id, "query": query.id, "status": status}
                        ),
                        flush=True,
                    )
                run = ProfileDevRun(
                    dev_set_hash=dev_set.id,
                    catalogue_snapshot=legacy.catalogue_snapshot,
                    bundle_id=bundle.id,
                    space=bundle.space,
                    results=results,
                )
                _write(
                    args.output / (bundle.space.recipe_id + "-run.json"),
                    run.model_dump(mode="json"),
                )
                report = score_profile_dev_run(
                    dev_set, run, dev_set_hash=dev_set.id, product_categories=categories
                )
                report["assessed_at"] = now.isoformat()
                _write(args.output / (bundle.space.recipe_id + "-report.json"), report)
                return report

            profile_report = compare(enriched, producer)
        with GeminiEmbeddingProducer(
            settings, cache, ledger=ledger, recipe_id=legacy.space.recipe_id
        ) as producer:
            image_report = compare(legacy, producer)
        summary = {
            "status": "provisional_dev_comparison_not_promoted",
            "products": len(vectors),
            "profile_bundle_id": enriched.id,
            "accounted_total_eur": str(ledger.accounted_eur),
            "profile_precision_at_k": profile_report["mean_precision_at_k"],
            "image_precision_at_k": image_report["mean_precision_at_k"],
            "profile_category_recall_at_k": profile_report["mean_required_category_recall_at_k"],
            "image_category_recall_at_k": image_report["mean_required_category_recall_at_k"],
        }
        _write(args.output / "summary.json", summary)
        return summary


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--catalogue", type=Path, default=Path("data/catalogue/expanded-beta-catalogue.json")
    )
    parser.add_argument("--media", type=Path, default=Path("data/catalogue/picks-media.json"))
    parser.add_argument(
        "--image-vectors",
        type=Path,
        default=Path("data/catalogue/expanded-image-vectors-2026-11-30.json"),
    )
    parser.add_argument(
        "--dev-set", type=Path, default=Path("data/catalogue/product-profile-dev-queries-v1.json")
    )
    parser.add_argument("--dev-set-hash", required=True)
    parser.add_argument(
        "--recipe",
        choices=[PROFILE_RECIPE_ID, ENGLISH_PROFILE_RECIPE_ID],
        default=PROFILE_RECIPE_ID,
        help="Exact sourced descriptor recipe; existing caches stay separate",
    )
    parser.add_argument(
        "--image-paths",
        type=Path,
        required=True,
        help="Private JSON mapping source hashes to local files",
    )
    parser.add_argument("--cache", type=Path, required=True)
    parser.add_argument(
        "--ledger",
        type=Path,
        required=True,
        help="Reuse the same allowance for every pass operation",
    )
    parser.add_argument("--cap-eur", type=Decimal, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--postal-code", default="80331")
    parser.add_argument(
        "--fulfilment-mode", choices=["delivery", "self_transport"], default="delivery"
    )
    parser.add_argument("--product-limit", type=int, default=500)
    args = parser.parse_args()
    try:
        if args.product_limit <= 0:
            raise ValueError("product limit must be positive")
        print(json.dumps(execute(args)), flush=True)
        return 0
    except EmbeddingFailure as exc:
        print(json.dumps({"status": "stopped", "code": exc.code}), flush=True)
    except (ValueError, KeyError, OSError, CatalogueStoreError, ApiCostLimit):
        print(
            json.dumps({"status": "stopped", "code": "OPERATOR_INPUT_OUTPUT_OR_SPEND_ERROR"}),
            flush=True,
        )
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
