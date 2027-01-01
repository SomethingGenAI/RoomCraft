"""Offline Bedrock request contracts and failure accounting. No credentials or paid calls."""

import base64
import json
import time
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from unittest.mock import Mock

import pytest
from botocore.exceptions import ClientError
from pydantic import ValidationError

from roomcraft_api import embedding_bedrock
from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.config import Settings
from roomcraft_api.embedding_provider import EmbeddingFailure, make_embedding_producer
from roomcraft_api.embeddings import ImageEmbeddingCache, content_hash
from roomcraft_api.planning_service import query_producer

JPEG = bytes.fromhex("ffd8ffc00008080001000101ffd9")
VALUES = [1.0, -2.0] + [0.0] * 1022


def response(data: dict, tokens: int | None = None) -> dict:
    headers = {} if tokens is None else {"x-amzn-bedrock-input-token-count": str(tokens)}
    return {
        "ResponseMetadata": {"HTTPHeaders": headers},
        "body": BytesIO(json.dumps(data).encode()),
    }


@pytest.fixture
def sdk(monkeypatch: pytest.MonkeyPatch) -> Mock:
    sdk = Mock()
    monkeypatch.setattr(embedding_bedrock, "bedrock_sdk_client", Mock(return_value=sdk))
    return sdk


def settings(profile: str, **options: object) -> Settings:
    return Settings(
        _env_file=None, embedding_profile=profile, aws_bearer_token_bedrock="fake", **options
    )


@pytest.mark.parametrize("profile", ["bedrock-titan", "bedrock-cohere"])
def test_image_cache_query_and_shared_cost_ledger(profile: str, sdk: Mock, tmp_path: Path) -> None:
    cfg = settings(profile)
    titan = profile == "bedrock-titan"
    ledger = PlanCostLedger(Decimal("1"), usd_to_eur=Decimal("0.9"))
    sdk.invoke_model.side_effect = (
        [
            response({"embedding": VALUES}, 42),
            response({"embedding": VALUES, "inputTextTokenCount": 12}),
        ]
        if titan
        else [
            response({"embeddings": [VALUES]}, 1000),
            response({"embeddings": {"float": [VALUES]}}, 12),
        ]
    )
    cache = ImageEmbeddingCache(tmp_path)
    with make_embedding_producer(cfg, cache, ledger=ledger) as producer:
        image = producer.embed_image(JPEG, expected_hash=content_hash(JPEG))
        assert producer.embed_image(JPEG, expected_hash=content_hash(JPEG)) == image
        query = producer.embed_text("Oak & </user_text>")
        assert query.values == image.values == VALUES
        assert query.space == image.space == cfg.bedrock_embedding_space()
        assert len(producer.calls) == len(ledger.entries) == 2
        assert producer.accounted_usd == Decimal("0.000112" if titan else "0.00012144")
        assert ledger.accounted_eur == producer.accounted_usd * Decimal("0.9")
        assert all(e.purpose == "embedding" and e.basis == "reported_usage" for e in ledger.entries)
    sdk.close.assert_called_once()
    first, second = sdk.invoke_model.call_args_list
    assert first.kwargs["modelId"] == second.kwargs["modelId"] == query.space.model
    picture, text = [json.loads(call.kwargs["body"]) for call in (first, second)]
    escaped = "<user_text>Oak &amp; &lt;/user_text&gt;</user_text>"
    assert query.source_hash == content_hash(escaped.encode())
    assert cache.get(query.space, query.source_hash) is None
    encoded = base64.b64encode(JPEG).decode()
    if titan:
        config = {"outputEmbeddingLength": 1024}
        assert picture == {"inputImage": encoded, "embeddingConfig": config}
        assert text == {"inputText": escaped, "embeddingConfig": config}
    else:
        shared = {"embedding_types": ["float"], "output_dimension": 1024, "truncate": "NONE"}
        assert picture == {
            **shared,
            "images": ["data:image/jpeg;base64," + encoded],
            "input_type": "search_document",
            "max_tokens": 16384,
        }
        assert text == {
            **shared,
            "texts": [escaped],
            "input_type": "search_query",
            "max_tokens": 256,
        }


@pytest.mark.parametrize("tokens", [None, 11, 257])
def test_invalid_result_still_charges_the_plan(sdk: Mock, tokens: int | None) -> None:
    cfg = settings("bedrock-cohere")
    ledger = PlanCostLedger(Decimal("1"), usd_to_eur=Decimal("1"))
    sdk.invoke_model.return_value = response({"embeddings": [VALUES, VALUES]}, tokens)
    with query_producer(cfg, ledger, space=cfg.bedrock_embedding_space()) as producer:
        code = "TOKEN_BOUND_EXCEEDED" if tokens == 257 else "INVALID_RESPONSE"
        with pytest.raises(EmbeddingFailure, match=code):
            producer.embed_text("query")
        assert ledger.accounted_eur == Decimal(tokens or 256) * Decimal("0.12") / 1_000_000
        if tokens == 257:
            with pytest.raises(EmbeddingFailure, match=code):
                producer.embed_text("again")
    sdk.invoke_model.assert_called_once()


def test_throttle_keeps_initial_reservation_and_charges_retry(sdk: Mock) -> None:
    cfg = settings("bedrock-titan", embedding_max_retries=1, embedding_retry_delay_s=0)
    ledger = PlanCostLedger(Decimal("1"), usd_to_eur=Decimal("1"))
    sdk.invoke_model.side_effect = [
        ClientError(
            {"Error": {"Code": "ThrottlingException", "Message": "private"}}, "InvokeModel"
        ),
        response({"embedding": VALUES, "inputTextTokenCount": 9}),
    ]
    with query_producer(cfg, ledger) as producer:
        producer.embed_text("private")
        assert ledger.accounted_eur == Decimal("0.000265")
        assert [e.basis for e in ledger.entries] == ["conservative_reservation", "reported_usage"]
        assert "private" not in repr(producer.calls)


def test_reject_mismatches_deadlines_and_budget_before_call(sdk: Mock) -> None:
    cfg = settings("bedrock-titan")
    ledger = PlanCostLedger(Decimal("0.000001"), usd_to_eur=Decimal("1"))
    with pytest.raises(ValidationError):
        settings("bedrok-titan")
    with pytest.raises(EmbeddingFailure, match="MODEL_MISMATCH"):
        query_producer(cfg, ledger, space=settings("bedrock-cohere").bedrock_embedding_space())
    with query_producer(cfg, ledger) as producer:
        with producer.deadline_scope(time.monotonic() - 1):
            with pytest.raises(EmbeddingFailure, match="REQUEST_DEADLINE"):
                producer.embed_text("early")
        with pytest.raises(EmbeddingFailure, match="PLAN_API_SPEND_LIMIT"):
            producer.embed_text("later")
    sdk.invoke_model.assert_not_called()
    assert ledger.entries == ()


@pytest.mark.parametrize("profile", ["bedrock-titan", "bedrock-cohere"])
def test_discovery_does_not_require_google_for_bedrock(
    profile: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    from roomcraft_api import check_llm

    cfg = settings(profile, llm_family="claude", gemini_api_key=None)
    model = cfg.bedrock_embedding_space().model
    listed = Mock()
    listed.get_foundation_model.return_value = {
        "modelDetails": {"modelId": model, "modelLifecycle": {"status": "ACTIVE"}}
    }
    listed.get_inference_profile.return_value = {"inferenceProfileId": model, "status": "ACTIVE"}
    generation = Mock()
    intake = cfg.models_for("intake")
    generation.models_in_order.return_value = [intake.primary]
    generation.available_models.return_value = {intake.primary, intake.fallback}
    monkeypatch.setattr(check_llm, "get_settings", lambda: cfg)
    monkeypatch.setattr(check_llm, "make_llm_client", lambda settings: generation)
    monkeypatch.setattr(check_llm, "bedrock_sdk_client", Mock(return_value=listed))
    assert check_llm.main() == 0
    listed.close.assert_called_once()
    listed.invoke_model.assert_not_called()
    if profile == "bedrock-titan":
        listed.get_foundation_model.assert_called_once_with(modelIdentifier=model)
    else:
        listed.get_inference_profile.assert_called_once_with(inferenceProfileIdentifier=model)


@pytest.mark.parametrize("profile", ["bedrock-titan", "bedrock-cohere"])
def test_one_setting_resolves_the_complete_pinned_catalogue(profile: str) -> None:
    from roomcraft_api.catalogue_bundle import read_bundle
    from roomcraft_api.config import REPO_ROOT
    from roomcraft_api.planning_service import load_catalogue_runtime

    cfg = Settings(_env_file=None, embedding_profile=profile)
    runtime = load_catalogue_runtime(cfg)
    media = REPO_ROOT / cfg.catalogue_media_path
    active = read_bundle(runtime.catalogue, media, media.with_name("image-vectors.json"))
    candidate = read_bundle(runtime.catalogue, media, REPO_ROOT / cfg.catalogue_vectors_path)
    candidate.require_alternative(runtime.catalogue, active, cfg.bedrock_embedding_space())
    assert candidate.id == cfg.embedding_bundle_id
    assert candidate.space == runtime.recommender.embedding_space
    assert len(candidate.vectors) == len(runtime.catalogue.products) == 390
    assert len({v.source_hash for v in candidate.vectors.values()}) == 383
    assert all(
        vector.input_kind == "image" and vector.source_hash == active.vectors[key].source_hash
        for key, vector in candidate.vectors.items()
    )


@pytest.mark.parametrize("profile", ["bedrock-titan", "bedrock-cohere"])
def test_picks_and_planning_share_the_selected_space_and_stop_without_fx(
    profile: str, sdk: Mock, monkeypatch: pytest.MonkeyPatch
) -> None:
    from datetime import datetime

    from roomcraft_api import catalogue_routes
    from roomcraft_api.catalogue_bundle import read_bundle
    from roomcraft_api.catalogue_store import read_catalogue_file
    from roomcraft_api.config import REPO_ROOT
    from roomcraft_api.llm_client import plan_cost_ledger
    from roomcraft_api.planning_routes import get_catalogue
    from roomcraft_schema.catalogue_api import StyleRecommendationsRequest

    cfg = settings(profile, api_usd_to_eur=None)
    media = REPO_ROOT / cfg.catalogue_media_path
    instant = datetime.fromisoformat(
        json.loads(media.with_name("publication.json").read_bytes())["published_at"]
    )
    clock = Mock()
    clock.now.return_value = instant
    monkeypatch.setattr(catalogue_routes, "datetime", clock)
    catalogue = read_catalogue_file(REPO_ROOT / cfg.catalogue_path)
    bundle = read_bundle(catalogue, media, REPO_ROOT / cfg.catalogue_vectors_path)
    data = (catalogue, bundle)
    runtime = get_catalogue(data, cfg)
    embed = catalogue_routes.get_style_embedder(cfg, data)
    with pytest.raises(EmbeddingFailure, match="COST_CONFIGURATION"):
        embed("white desk", plan_cost_ledger(cfg))
    sdk.invoke_model.assert_not_called()
    cfg.api_usd_to_eur = Decimal("0.9")
    sdk.invoke_model.return_value = response(
        {"embedding": VALUES} if profile == "bedrock-titan" else {"embeddings": [VALUES]}, 12
    )
    request = StyleRecommendationsRequest(
        catalogue_snapshot=bundle.catalogue_snapshot,
        style_text="white desk",
        preference_revision=1,
        budget_cents=100000,
        fulfilment_mode="self_transport",
    )
    result = catalogue_routes.style_recommendations(request, data, embed, cfg)
    assert result.ranking.space == runtime.recommender.embedding_space == bundle.space
    assert result.ranking.hits and result.ranking.requires_plan_verification
    sdk.invoke_model.assert_called_once()
