"""Compare Bedrock image embeddings with the recorded Gemini run on the ROO-123 dev queries.

    uv run python eval/embedding_compare_dev.py \\
        --image-paths .roomcraft-cache/product-profile-image-paths.json \\
        --out eval/results/embedding-compare-<date>.json

Exploration only: nothing is promoted and the catalogue keeps its Gemini vectors. Swapping
needs a schema change first (``EmbeddingSpace.provider`` is ``"google"`` only).

For each Bedrock model (Cohere Embed v4 and Titan Multimodal G1, both in eu-central-1), the
script embeds the 80 catalogue photos and the ten ``furniture_retrieval.jsonl`` style queries,
then ranks the same eligible candidates the Gemini run ranked (category, item price and
width filters from the Gemini index). It scores relevant-in-top-3 against the predeclared
labels and puts the recorded Gemini result (``furniture_retrieval_run.json``) next to it.
No Gemini call is made.

Images come from a private manifest of recorded image hash -> local file, the same one
``profile_run`` uses; every file is hash-checked before the first paid request and nothing is
fetched. Requests stop at ``--max-requests``; cost is a few cents (Bedrock on-demand prices).
Dev data only; never run this on the held-out set.
"""

from __future__ import annotations

import argparse
import base64
import json
import math
import sys
import time
from pathlib import Path
from typing import Any

from furniture_retrieval_dev import AS_OF, DATA, ROOT, Query

from roomcraft_api.catalogue import centimetres, validate_catalogue
from roomcraft_api.config import get_settings
from roomcraft_api.embedding_profiles import product_embedding_input
from roomcraft_api.embeddings import CatalogueVectorIndex, content_hash
from roomcraft_api.llm_bedrock import bedrock_sdk_client
from roomcraft_schema import CatalogueMedia
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector

DIMENSIONS = 1024
MAX_IMAGE_BYTES = 5_000_000


def _cohere(kind: str, payload: str, mime: str = "") -> dict[str, Any]:
    if kind == "image":
        return {
            "images": [f"data:{mime};base64,{payload}"],
            "input_type": "image",
            "embedding_types": ["float"],
            "output_dimension": DIMENSIONS,
        }
    return {
        "texts": [payload],
        "input_type": "search_query",
        "embedding_types": ["float"],
        "output_dimension": DIMENSIONS,
    }


def _titan(kind: str, payload: str, mime: str = "") -> dict[str, Any]:
    key = "inputImage" if kind == "image" else "inputText"
    return {key: payload, "embeddingConfig": {"outputEmbeddingLength": DIMENSIONS}}


MODELS = {
    "eu.cohere.embed-v4:0": (_cohere, lambda out: out["embeddings"]["float"][0]),
    "amazon.titan-embed-image-v1": (_titan, lambda out: out["embedding"]),
}


def _mime(data: bytes) -> str:
    if data.startswith(b"\x89PNG"):
        return "image/png"
    if data.startswith(b"\xff\xd8"):
        return "image/jpeg"
    if data[8:12] == b"WEBP":
        return "image/webp"
    raise ValueError("unsupported image type")


def _unit(values: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in values))
    return [v / norm for v in values]


class Embedder:
    def __init__(self, client: Any, max_requests: int) -> None:  # noqa: ANN401
        self.client = client
        self.max_requests = max_requests
        self.requests = 0
        self.elapsed_s = 0.0

    def __call__(self, model: str, kind: str, payload: str, mime: str = "") -> list[float]:
        if self.requests >= self.max_requests:
            raise RuntimeError("request limit reached")
        build, read = MODELS[model]
        self.requests += 1
        started = time.monotonic()
        response = self.client.invoke_model(
            modelId=model,
            body=json.dumps(build(kind, payload, mime)),
            contentType="application/json",
            accept="application/json",
        )
        self.elapsed_s += time.monotonic() - started
        return _unit(read(json.loads(response["body"].read())))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--image-paths", type=Path, required=True)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--max-requests", type=int, default=200)
    parser.add_argument("--model", action="append", choices=sorted(MODELS))
    args = parser.parse_args()
    models = args.model or sorted(MODELS)

    queries = [
        Query.model_validate_json(line)
        for line in (ROOT / "eval/dev/furniture_retrieval.jsonl").read_text().splitlines()
        if line.strip()
    ]
    catalogue = CatalogueFile.model_validate_json(
        (DATA / "expanded-beta-catalogue.json").read_bytes()
    )
    media = CatalogueMedia.model_validate_json((DATA / "picks-media.json").read_bytes())
    export = json.loads((DATA / "expanded-image-vectors-2026-11-30.json").read_text())
    space = EmbeddingSpace.model_validate(export["gemini_space"])
    gemini_vectors = {
        row["product_id"]: EmbeddingVector.model_validate(row["gemini"])
        for row in export["products"]
    }
    validation = validate_catalogue(catalogue, postal_code="80331", as_of=AS_OF)
    index = CatalogueVectorIndex(catalogue, validation, space, gemini_vectors)
    recorded = json.loads((ROOT / "eval/dev/furniture_retrieval_run.json").read_text())
    if not index.snapshot_id == export["catalogue_snapshot_id"] == recorded["catalogue_snapshot"]:
        raise ValueError("vectors, recorded run and catalogue must share one snapshot")

    # Hash-check every local photo before the first paid request.
    manifest = json.loads(args.image_paths.read_text())
    records = {record.product_id: record for record in media.products}
    images: dict[str, tuple[str, str]] = {}
    for product in catalogue.products:
        image_hash = product_embedding_input(product, records.get(product.id)).image_hash
        data = Path(manifest[image_hash]).read_bytes()
        if len(data) > MAX_IMAGE_BYTES or content_hash(data) != image_hash:
            raise ValueError(f"{product.id}: local image does not match its recorded hash")
        images[product.id] = (base64.b64encode(data).decode(), _mime(data))
    needed = len(models) * (len(images) + len(queries))
    if needed > args.max_requests:
        raise SystemExit(f"needs {needed} requests; raise --max-requests to run")

    # Eligible candidates per query, exactly as the Gemini run filtered them.
    widths = {p.id: centimetres(p.dimensions.width) for p in catalogue.products if p.dimensions}
    probe = next(iter(gemini_vectors.values()))
    candidates: dict[str, list[str]] = {}
    for query in queries:
        too_wide = [p for p in images if p not in widths or widths[p] > query.max_width_cm]
        ranking = index.rank(
            probe,
            limit=len(images),
            category=query.category,
            max_unit_price_cents=query.max_price_cents,
            exclude_product_ids=too_wide,
        )
        candidates[query.id] = [hit.product_id for hit in ranking.hits]

    settings = get_settings()
    embed = Embedder(bedrock_sdk_client(settings, "bedrock-runtime", 30), args.max_requests)
    gemini = {r["query"]["id"]: r["top3"] for r in recorded["results"]}
    report: dict[str, Any] = {
        "status": "dev_exploration_not_promoted",
        "catalogue_snapshot": index.snapshot_id,
        "region": settings.aws_region,
        "dimensions": DIMENSIONS,
        "queries": {},
        "summary": {},
    }
    for model in models:
        vectors = {pid: embed(model, "image", data, mime) for pid, (data, mime) in images.items()}
        relevant_top3 = first_relevant = 0
        for query in queries:
            q = embed(model, "text", query.style)
            scored = sorted(
                (
                    (sum(a * b for a, b in zip(q, vectors[pid], strict=True)), pid)
                    for pid in candidates[query.id]
                ),
                reverse=True,
            )[:3]
            top3 = [
                {
                    "product_id": pid,
                    "cosine": round(score, 4),
                    "relevant": pid in query.relevant_ids,
                }
                for score, pid in scored
            ]
            relevant_top3 += sum(hit["relevant"] for hit in top3)
            first_relevant += bool(top3 and top3[0]["relevant"])
            row = report["queries"].setdefault(
                query.id,
                {
                    "candidates": len(candidates[query.id]),
                    "gemini_relevant_in_top3": sum(h["relevant"] for h in gemini[query.id]),
                },
            )
            row[model] = top3
        report["summary"][model] = {
            "relevant_in_top3": relevant_top3,
            "first_result_relevant": first_relevant,
        }
    report["summary"]["gemini-embedding-2 (recorded)"] = {
        "relevant_in_top3": sum(sum(h["relevant"] for h in top3) for top3 in gemini.values()),
        "first_result_relevant": sum(bool(t and t[0]["relevant"]) for t in gemini.values()),
    }
    report["requests"] = embed.requests
    report["provider_elapsed_s"] = round(embed.elapsed_s, 2)
    text = json.dumps(report, indent=2, ensure_ascii=False) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text)
    print(json.dumps(report["summary"], indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
