"""Select style retrieval independently of the planning and intake models."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from roomcraft_schema.embeddings import EmbeddingSpace

from .api_cost import PlanCostLedger
from .config import Settings, get_settings
from .embedding_client import EmbeddingCall as EmbeddingCall
from .embedding_client import EmbeddingFailure, EmbeddingProducer
from .embedding_gemini import QUERY_TEMPLATE as QUERY_TEMPLATE
from .embedding_gemini import RECIPE_ID as RECIPE_ID
from .embedding_gemini import GeminiEmbeddingProducer
from .embedding_profiles import IMAGE_RECIPE_ID
from .embeddings import ImageEmbeddingCache


def make_embedding_producer(
    settings: Settings,
    cache: ImageEmbeddingCache,
    *,
    ledger: PlanCostLedger | None = None,
    space: EmbeddingSpace | None = None,
    deadline: float | None = None,
) -> EmbeddingProducer:
    """Reject cross-profile queries before opening any provider transport."""
    if space is not None and not matches_profile(settings, space):
        raise EmbeddingFailure("MODEL_MISMATCH")
    if settings.embedding_profile == "gemini":
        return GeminiEmbeddingProducer(
            settings,
            cache,
            ledger=ledger,
            recipe_id=space.recipe_id if space else IMAGE_RECIPE_ID,
            deadline=deadline,
        )
    from .embedding_bedrock import BedrockEmbeddingProducer

    return BedrockEmbeddingProducer(settings, cache, ledger=ledger, deadline=deadline)


def matches_profile(settings: Settings, space: EmbeddingSpace) -> bool:
    if settings.embedding_profile != "gemini":
        return space == settings.bedrock_embedding_space()
    return space.provider == "google" and (space.model, space.model_revision, space.dimensions) == (
        settings.embedding_model,
        settings.embedding_model_revision,
        settings.embedding_dimensions,
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "image", type=Path, help="Local PNG/JPEG already acquired from a known source"
    )
    parser.add_argument("--sha256", required=True, help="Recorded sha256:... of the image bytes")
    parser.add_argument("--cache", type=Path, default=Path(".roomcraft-cache/embeddings"))
    args = parser.parse_args()
    producer = None
    try:
        settings = get_settings()
        with args.image.open("rb") as handle:
            data = handle.read(settings.embedding_max_image_bytes + 1)
        with make_embedding_producer(settings, ImageEmbeddingCache(args.cache)) as producer:
            vector = producer.embed_image(data, expected_hash=args.sha256)
        print(json.dumps({"status": "ok", "space": vector.space.model_dump()}))
        return 0
    except (EmbeddingFailure, OSError, ValueError) as exc:
        code = exc.code if isinstance(exc, EmbeddingFailure) else "LOCAL_INPUT_OR_CACHE_ERROR"
        print(json.dumps({"status": "error", "code": code}))
        return 1
    finally:
        if producer is not None:
            print(json.dumps({"calls": [asdict(call) for call in producer.calls]}))


if __name__ == "__main__":
    sys.exit(main())
