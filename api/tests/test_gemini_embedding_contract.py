"""Offline contracts for Gemini queries that must survive a provider switch."""

import json
from datetime import datetime
from decimal import Decimal
from pathlib import Path

import pytest
from test_embedding_provider import FakeClient, _response
from test_embedding_provider import sdk as sdk
from test_embedding_provider import settings as settings
from test_embeddings import _indexed, _vector
from test_embeddings import space as space

from roomcraft_api.api_cost import ApiCostEntry, PlanCostLedger
from roomcraft_api.catalogue import validate_catalogue
from roomcraft_api.catalogue_bundle import read_bundle
from roomcraft_api.catalogue_store import read_catalogue_file
from roomcraft_api.config import Settings
from roomcraft_api.embedding_provider import EmbeddingFailure, GeminiEmbeddingProducer
from roomcraft_api.embeddings import CatalogueVectorIndex, ImageEmbeddingCache, content_hash
from roomcraft_schema.catalogue import CatalogueFile
from roomcraft_schema.embeddings import EmbeddingSpace, EmbeddingVector


def test_stored_gemini_queries_keep_their_december_image_rankings() -> None:
    """Freeze observed ordering for these dated inputs, without judging relevance."""
    root = Path(__file__).resolve().parents[2] / "data/catalogue"
    snapshot = root / "student-room-2026-12-17"
    catalogue = read_catalogue_file(snapshot / "catalogue.json")
    bundle = read_bundle(catalogue, snapshot / "media.json", snapshot / "image-vectors.json")
    published = json.loads((snapshot / "publication.json").read_bytes())["published_at"]
    validation = validate_catalogue(
        catalogue,
        postal_code="80331",
        as_of=datetime.fromisoformat(published),
        fulfilment_mode="self_transport",
    )
    index = CatalogueVectorIndex(catalogue, validation, bundle.space, bundle.vectors)
    queries = json.loads((root / "picks-rag-dev-queries.json").read_bytes())["queries"]
    rankings = {}
    for row in queries:
        query = EmbeddingVector.model_validate(row["vector"])
        result = index.rank(query, limit=len(catalogue.products))
        assert len(result.hits) == 390 and not result.excluded
        rankings[row["id"]] = [hit.product_id for hit in result.hits[:3]]
    assert rankings == {
        "scandinavian": ["ikea_30553706", "ikea_10422504", "ikea_00457235"],
        "minimal": ["ikea_59618199", "ikea_00635167", "ikea_89417156"],
        "cosy": ["ikea_10559257", "ikea_39319686", "ikea_30405042"],
        "industrial": ["ikea_40177233", "ikea_40575029", "ikea_90525961"],
    }


def test_query_hashes_exact_wire_text_and_preserves_raw_values(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    values = [3.0, -4.0] + [0.0] * 766
    sdk.responses = [_response(values)]
    with GeminiEmbeddingProducer(settings, ImageEmbeddingCache(tmp_path)) as producer:
        query = producer.embed_text("  Grün & </user_text>  ")

    prepared = (
        "task: search result | query: <user_text>  Grün &amp; &lt;/user_text&gt;  </user_text>"
    )
    assert sdk.requests[0]["contents"] == prepared
    assert sdk.requests[0]["config"].output_dimensionality == query.space.dimensions == 768
    assert query.source_hash == content_hash(prepared.encode("utf-8"))
    assert query.values == values


def test_truncated_query_still_charges_reported_usage_to_shared_ledger(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    settings.embedding_text_usd_per_million_tokens = Decimal("0.30")
    ledger = PlanCostLedger(Decimal("0.01"), usd_to_eur=Decimal("0.90"))
    sdk.responses = [_response(tokens=50, truncated=True)]
    with GeminiEmbeddingProducer(
        settings, ImageEmbeddingCache(tmp_path), ledger=ledger
    ) as producer:
        with pytest.raises(EmbeddingFailure, match="INVALID_RESPONSE"):
            producer.embed_text("warm oak")

    assert ledger.entries == (ApiCostEntry("embedding", Decimal("0.0000135"), "reported_usage"),)
    assert ledger.accounted_eur == Decimal("0.0000135")


def test_index_rejects_query_differing_only_by_model(
    catalogue: CatalogueFile, space: EmbeddingSpace
) -> None:
    index, _ = _indexed(catalogue, space)
    other_model = space.model_copy(update={"model": "another-model"})
    query = _vector(other_model, [1.0, 0.0], b"warm oak", "text")
    with pytest.raises(ValueError, match="same embedding space"):
        index.rank(query, limit=1)
