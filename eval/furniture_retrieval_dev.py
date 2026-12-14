"""Run ROO-123 against the dated catalogue snapshot and write a JSON record to stdout."""

import json
from dataclasses import asdict
from datetime import datetime
from pathlib import Path

from pydantic import BaseModel, Field

from roomcraft_api.catalogue import centimetres, validate_catalogue
from roomcraft_api.config import get_settings
from roomcraft_api.embedding_provider import EmbeddingFailure, GeminiEmbeddingProducer
from roomcraft_api.embeddings import CatalogueVectorIndex, ImageEmbeddingCache
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/catalogue"
AS_OF = datetime.fromisoformat("2026-11-30T18:44:53.926427+00:00")


class Query(BaseModel):
    id: str
    style: str = Field(min_length=1)
    category: str
    max_price_cents: int = Field(ge=0)
    max_width_cm: int = Field(gt=0)
    relevant_ids: list[str]
    label_basis: str


def main() -> None:
    cases = [
        Query.model_validate_json(line)
        for line in (ROOT / "eval/dev/furniture_retrieval.jsonl").read_text().splitlines()
        if line.strip()
    ]
    catalogue = CatalogueFile.model_validate_json(
        (DATA / "expanded-beta-catalogue.json").read_bytes()
    )
    export = json.loads((DATA / "expanded-image-vectors-2026-11-30.json").read_text())
    space = EmbeddingSpace.model_validate(export["gemini_space"])
    vectors = {
        row["product_id"]: EmbeddingVector.model_validate(row["gemini"])
        for row in export["products"]
    }
    validation = validate_catalogue(catalogue, postal_code="80331", as_of=AS_OF)
    index = CatalogueVectorIndex(catalogue, validation, space, vectors)
    if index.snapshot_id != export["catalogue_snapshot_id"]:
        raise ValueError("Vector export belongs to a different catalogue snapshot")
    products = {p.id: p for p in catalogue.products}
    widths = {p.id: centimetres(p.dimensions.width) for p in catalogue.products if p.dimensions}
    results = []
    with GeminiEmbeddingProducer(
        get_settings(), ImageEmbeddingCache(ROOT / ".roomcraft-cache/image-embeddings")
    ) as producer:
        if producer.space != space:
            raise ValueError("Configured query embedding space differs from the saved photo space")
        for case in cases:
            query = producer.embed_text(case.style)
            too_wide = [
                product_id
                for product_id in products
                if product_id not in widths or widths[product_id] > case.max_width_cm
            ]
            ranking = index.rank(
                query,
                limit=3,
                category=case.category,
                max_unit_price_cents=case.max_price_cents,
                exclude_product_ids=too_wide,
            )
            candidates = products.keys() - ranking.excluded.keys()
            if missing := set(case.relevant_ids) - candidates:
                raise ValueError(f"{case.id} has ineligible positive labels: {sorted(missing)}")
            hits = []
            for hit in ranking.hits:
                product = products[hit.product_id]
                width = widths[hit.product_id]
                if (
                    product.category != case.category
                    or hit.unit_price_cents > case.max_price_cents
                    or width > case.max_width_cm
                ):
                    raise ValueError(f"{case.id} returned an out-of-bounds hit: {hit.product_id}")
                hits.append(
                    {
                        **hit.model_dump(mode="json"),
                        "title": product.title,
                        "width_cm": str(width),
                        "relevant": hit.product_id in case.relevant_ids,
                    }
                )
            results.append(
                {"query": case.model_dump(), "candidate_count": len(candidates), "top3": hits}
            )
        calls = [asdict(call) for call in producer.calls]

    print(
        json.dumps(
            {
                "catalogue_snapshot": index.snapshot_id,
                "catalogue_as_of": AS_OF.isoformat(),
                "space": space.model_dump(),
                "results": results,
                "provider_calls": calls,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    try:
        main()
    except EmbeddingFailure as error:
        raise SystemExit(f"Gemini embedding failed: {error.code}") from None
