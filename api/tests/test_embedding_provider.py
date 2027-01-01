"""Synthetic SDK responses exercise failure boundaries, never live provider quality."""

from __future__ import annotations

import time
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest
from google.genai import types
from pydantic import SecretStr, ValidationError

from roomcraft_api import embedding_client, embedding_gemini
from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.config import Settings
from roomcraft_api.embedding_provider import EmbeddingFailure, GeminiEmbeddingProducer
from roomcraft_api.embeddings import ImageEmbeddingCache, content_hash

JPEG = bytes.fromhex("ffd8ff") + b"synthetic-test-image" + bytes.fromhex("ffd9")


class FakeError(Exception):
    def __init__(self, code: int | None) -> None:
        self.code = code
        super().__init__("Sensitive text and credential must never reach public output")


class FakeClient:
    def __init__(self) -> None:
        self.models = self
        self.metadata = types.Model(
            name="models/synthetic-embedding-test",
            version="test",
            supported_actions=["embedContent"],
        )
        self.responses: list[object] = []
        self.requests: list[dict[str, object]] = []
        self.closed = False

    def get(self, **_: object) -> types.Model:
        return self.metadata

    def embed_content(self, **kwargs: object) -> types.EmbedContentResponse:
        self.requests.append(kwargs)
        result = self.responses.pop(0) if self.responses else _response()
        if isinstance(result, Exception):
            raise result
        return result() if callable(result) else result

    def close(self) -> None:
        self.closed = True


def _response(
    values: list[float] | None = None, *, tokens: int | None = 100, truncated: bool = False
) -> types.EmbedContentResponse:
    return types.EmbedContentResponse(
        embeddings=[types.ContentEmbedding(values=values if values is not None else [1.0] * 768)],
        usage_metadata=types.UsageMetadata(prompt_token_count=tokens)
        if tokens is not None
        else None,
        truncated=truncated,
    )


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        gemini_api_key=SecretStr("synthetic-test-key"),
        embedding_model="synthetic-embedding-test",
        embedding_model_revision="test",
    )


@pytest.fixture
def sdk(monkeypatch: pytest.MonkeyPatch) -> FakeClient:
    fake = FakeClient()

    def factory(**kwargs: object) -> FakeClient:
        assert kwargs["http_options"].retry_options.attempts == 1
        return fake

    monkeypatch.setattr(embedding_gemini.genai, "Client", factory)
    return fake


def test_returned_vectors_share_space_cache_only_images(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    with GeminiEmbeddingProducer(settings, ImageEmbeddingCache(tmp_path)) as producer:
        image = producer.embed_image(JPEG, expected_hash=content_hash(JPEG))
        again = producer.embed_image(JPEG, expected_hash=content_hash(JPEG))
        query = producer.embed_text("white <bookcase> & shelves")
        assert image == again
        assert query.space == image.space
        assert image.input_kind == "image" and query.input_kind == "text"
        assert len(sdk.requests) == len(producer.calls) == 2
        assert producer.accounted_usd == Decimal("0.000065")
        assert all(c.cost_basis == "reported_tokens" for c in producer.calls)
        assert len(list(tmp_path.glob("*.json"))) == 1
    assert sdk.closed
    assert sdk.requests[0]["contents"][0].inline_data.mime_type == "image/jpeg"
    assert sdk.requests[1]["contents"] == (
        "task: search result | query: <user_text>white &lt;bookcase&gt; &amp; shelves</user_text>"
    )
    for request in sdk.requests:
        assert request["config"].task_type is None
        assert request["config"].http_options.retry_options.attempts == 1


def test_shared_generation_spend_blocks_embedding_before_provider(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    ledger = PlanCostLedger(Decimal("0.01"), usd_to_eur=Decimal("1"))
    generation = ledger.reserve("generation", Decimal("0.009"))
    ledger.settle(generation, None)
    with GeminiEmbeddingProducer(
        settings, ImageEmbeddingCache(tmp_path), ledger=ledger
    ) as producer:
        with pytest.raises(EmbeddingFailure, match="PLAN_API_SPEND_LIMIT"):
            producer.embed_text("warm wood")
    assert not sdk.requests and ledger.accounted_eur == Decimal("0.009")


@pytest.mark.parametrize("raises", [False, True])
def test_scoped_deadline_bounds_embeddings_and_restores_shared_producer(
    settings: Settings,
    sdk: FakeClient,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    raises: bool,
) -> None:
    monkeypatch.setattr(embedding_client.time, "monotonic", lambda: 0.0)
    ledger = PlanCostLedger(Decimal("0.01"), usd_to_eur=Decimal("1"))
    with GeminiEmbeddingProducer(
        settings, ImageEmbeddingCache(tmp_path), ledger=ledger, deadline=100
    ) as producer:
        try:
            with producer.deadline_scope(5):
                with producer.deadline_scope(50):
                    producer.embed_text("uncached substitution style")
                if raises:
                    raise ValueError("Authored adapter failure")
        except ValueError:
            assert raises
        assert sdk.requests[0]["config"].http_options.timeout == 5000
        assert producer.deadline == 100 and producer.ledger is ledger
        spent = ledger.accounted_eur
        producer.embed_text("another uncached style")
        assert sdk.requests[1]["config"].http_options.timeout == 20000
        assert ledger.accounted_eur > spent > 0
        assert len(producer.calls) == len(ledger.entries) == 2


def test_embedding_retry_cannot_exceed_substitution_deadline(
    settings: Settings, sdk: FakeClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = [0.0]
    monkeypatch.setattr(embedding_client.time, "monotonic", lambda: clock[0])
    settings.embedding_max_retries = 1
    settings.embedding_retry_delay_s = 0

    def slow_failure() -> None:
        clock[0] += 4
        raise FakeError(503)

    def late_answer() -> types.EmbedContentResponse:
        clock[0] += 2
        return _response()

    sdk.responses = [slow_failure, late_answer]
    with GeminiEmbeddingProducer(settings, ImageEmbeddingCache(tmp_path), deadline=100) as producer:
        with producer.deadline_scope(5), pytest.raises(EmbeddingFailure, match="DEADLINE"):
            producer.embed_text("new style")
        assert producer.deadline == 100
    assert [request["config"].http_options.timeout for request in sdk.requests] == [5000, 1000]


def test_shared_ledger_counts_retry_and_unknown_usage_without_reset(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    settings.embedding_max_retries = 1
    settings.embedding_retry_delay_s = 0
    sdk.responses = [FakeError(503), _response(tokens=None)]
    ledger = PlanCostLedger(Decimal("0.003"), usd_to_eur=Decimal("0.9"))
    with GeminiEmbeddingProducer(
        settings, ImageEmbeddingCache(tmp_path), ledger=ledger
    ) as producer:
        producer.embed_text("warm wood")
    assert ledger.accounted_eur == Decimal("0.00294912")
    assert len(ledger.entries) == len(sdk.requests) == 2
    assert all(e.basis == "conservative_reservation" for e in ledger.entries)
    # Rebuilding a producer for another tool/revision cannot reset the shared operation cap.
    with GeminiEmbeddingProducer(
        settings, ImageEmbeddingCache(tmp_path), ledger=ledger
    ) as producer:
        with pytest.raises(EmbeddingFailure, match="PLAN_API_SPEND_LIMIT"):
            producer.embed_text("minimal")
    assert len(sdk.requests) == 2


def test_cache_hits_do_not_charge_and_reported_usage_reconciles_reservations(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    ledger = PlanCostLedger(Decimal("0.01"), usd_to_eur=Decimal("0.9"))
    with GeminiEmbeddingProducer(
        settings, ImageEmbeddingCache(tmp_path), ledger=ledger
    ) as producer:
        producer.embed_image(JPEG, expected_hash=content_hash(JPEG))
        producer.embed_image(JPEG, expected_hash=content_hash(JPEG))
        producer.embed_text("warm wood")
    assert ledger.accounted_eur == Decimal("0.0000585")
    assert len(ledger.entries) == len(sdk.requests) == 2


def test_missing_conversion_blocks_paid_query(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    ledger = PlanCostLedger(Decimal("0.5"))
    with GeminiEmbeddingProducer(
        settings, ImageEmbeddingCache(tmp_path), ledger=ledger
    ) as producer:
        with pytest.raises(EmbeddingFailure, match="COST_CONFIGURATION"):
            producer.embed_text("warm wood")
    assert not sdk.requests and ledger.accounted_eur == 0


@pytest.mark.parametrize("kind", ["text", "image"])
def test_valid_embedding_at_reserved_cap_is_kept_and_next_paid_call_is_blocked(
    kind: str, settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    rate = (
        settings.embedding_text_usd_per_million_tokens
        if kind == "text"
        else settings.embedding_image_usd_per_million_tokens
    )
    cap = Decimal(settings.embedding_reservation_tokens) * rate / 1_000_000
    ledger = PlanCostLedger(cap, usd_to_eur=Decimal("1"))
    sdk.responses = [_response(tokens=settings.embedding_reservation_tokens)]
    with GeminiEmbeddingProducer(
        settings, ImageEmbeddingCache(tmp_path), ledger=ledger
    ) as producer:
        vector = (
            producer.embed_text("warm wood")
            if kind == "text"
            else producer.embed_image(JPEG, expected_hash=content_hash(JPEG))
        )
        assert vector.input_kind == kind
        assert producer.calls[-1].outcome == "ok"
        assert ledger.accounted_eur == cap
        if kind == "image":
            assert producer.embed_image(JPEG, expected_hash=content_hash(JPEG)) == vector
        with pytest.raises(EmbeddingFailure, match="PLAN_API_SPEND_LIMIT"):
            producer.embed_text("minimal")
    assert len(sdk.requests) == 1
    assert len(ledger.entries) == 1


def test_provider_overrun_is_accounted_but_no_vector_is_released(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    ledger = PlanCostLedger(Decimal("0.0017"), usd_to_eur=Decimal("1"))
    sdk.responses = [_response(tokens=9000)]
    with GeminiEmbeddingProducer(
        settings, ImageEmbeddingCache(tmp_path), ledger=ledger
    ) as producer:
        with pytest.raises(EmbeddingFailure, match="PLAN_API_SPEND_LIMIT"):
            producer.embed_text("warm wood")
        with pytest.raises(EmbeddingFailure, match="PLAN_API_SPEND_LIMIT"):
            producer.embed_text("minimal")
    assert ledger.accounted_eur == Decimal("0.0018")
    assert len(sdk.requests) == 1
    assert producer.calls[-1].outcome == "PLAN_API_SPEND_LIMIT"


def test_metadata_mismatch_stops_before_embedding(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    sdk.metadata.version = "changed"
    with pytest.raises(EmbeddingFailure, match="MODEL_MISMATCH"):
        GeminiEmbeddingProducer(settings, ImageEmbeddingCache(tmp_path))
    assert not sdk.requests and sdk.closed


@pytest.mark.parametrize(
    "data,digest,code",
    [(JPEG, "wrong", "IMAGE_HASH_MISMATCH"), (b"bad", content_hash(b"bad"), "IMAGE_FORMAT")],
)
def test_reject_bad_image_without_network(
    settings: Settings, sdk: FakeClient, tmp_path: Path, data: bytes, digest: str, code: str
) -> None:
    with GeminiEmbeddingProducer(settings, ImageEmbeddingCache(tmp_path)) as producer:
        with pytest.raises(EmbeddingFailure, match=code):
            producer.embed_image(data, expected_hash=digest)
    assert not sdk.requests and not list(tmp_path.iterdir())


def test_reject_oversize_inputs_without_network(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    settings.embedding_max_image_bytes = 1
    with GeminiEmbeddingProducer(settings, ImageEmbeddingCache(tmp_path)) as producer:
        for action, code in (
            (lambda: producer.embed_image(JPEG, expected_hash=content_hash(JPEG)), "IMAGE_SIZE"),
            (lambda: producer.embed_text(" "), "EMPTY_QUERY"),
            (lambda: producer.embed_text("x" * 8000), "QUERY_SIZE"),
        ):
            with pytest.raises(EmbeddingFailure, match=code):
                action()
    assert not sdk.requests


def test_credit_failure_is_sanitized_terminal_and_keeps_reservation(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    settings.embedding_max_retries = 2
    sdk.responses = [FakeError(402)]
    with GeminiEmbeddingProducer(settings, ImageEmbeddingCache(tmp_path)) as producer:
        for _ in range(2):
            with pytest.raises(EmbeddingFailure) as failure:
                producer.embed_text("private taste text")
            assert str(failure.value) == "CREDITS_EXHAUSTED"
        assert len(sdk.requests) == len(producer.calls) == 1
        assert producer.accounted_usd == Decimal(8192) * Decimal("0.20") / 1_000_000
        assert producer.calls[0].cost_basis == "conservative_reservation"
        assert "private" not in repr(producer.calls) and "Sensitive" not in repr(producer.calls)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "response",
    [
        _response([0.0] * 768),
        _response([1.0]),
        _response([float("nan")] * 768),
        _response(truncated=True),
        types.EmbedContentResponse(embeddings=[]),
    ],
)
def test_bad_provider_output_never_cached(
    settings: Settings, sdk: FakeClient, tmp_path: Path, response: types.EmbedContentResponse
) -> None:
    sdk.responses = [response]
    with GeminiEmbeddingProducer(settings, ImageEmbeddingCache(tmp_path)) as producer:
        with pytest.raises(EmbeddingFailure, match="INVALID_RESPONSE"):
            producer.embed_image(JPEG, expected_hash=content_hash(JPEG))
        assert producer.accounted_usd > 0
        assert producer.calls[0].outcome == "INVALID_RESPONSE"
    assert not list(tmp_path.iterdir())


def test_spend_reservation_blocks_before_request(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    settings.embedding_spend_cap_usd = Decimal("0.001")
    with GeminiEmbeddingProducer(settings, ImageEmbeddingCache(tmp_path)) as producer:
        with pytest.raises(EmbeddingFailure, match="SPEND_LIMIT"):
            producer.embed_text("white bookshelf")
        assert producer.accounted_usd == 0
    assert not sdk.requests


def test_retry_is_counted_and_cannot_reset_request_budget(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    settings.embedding_max_requests = 1
    settings.embedding_max_retries = 2
    settings.embedding_retry_delay_s = 0
    sdk.responses = [FakeError(503)]
    with GeminiEmbeddingProducer(settings, ImageEmbeddingCache(tmp_path)) as producer:
        with pytest.raises(EmbeddingFailure, match="REQUEST_LIMIT"):
            producer.embed_text("white bookshelf")
        assert len(producer.calls) == len(sdk.requests) == 1


def test_zero_shared_allowance_makes_no_paid_embedding_request(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    ledger = PlanCostLedger(Decimal(0), usd_to_eur=Decimal("0.9"))
    with GeminiEmbeddingProducer(
        settings, ImageEmbeddingCache(tmp_path), ledger=ledger
    ) as producer:
        with pytest.raises(EmbeddingFailure, match="PLAN_API_SPEND_LIMIT"):
            producer.embed_text("white bookshelf")
        assert producer.calls == [] and producer.accounted_usd == 0
    assert sdk.requests == [] and ledger.entries == ()


def test_transient_failure_retry_retains_possible_spend(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    settings.embedding_max_retries = 1
    settings.embedding_retry_delay_s = 0
    sdk.responses = [FakeError(503), _response(tokens=None)]
    with GeminiEmbeddingProducer(settings, ImageEmbeddingCache(tmp_path)) as producer:
        assert producer.embed_text("white bookshelf").input_kind == "text"
        assert len(producer.calls) == 2
        assert producer.accounted_usd == 2 * Decimal(8192) * Decimal("0.20") / 1_000_000


def test_unexpected_token_bound_blocks_subsequent_requests(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    sdk.responses = [_response(tokens=9000)]
    with GeminiEmbeddingProducer(settings, ImageEmbeddingCache(tmp_path)) as producer:
        for _ in range(2):
            with pytest.raises(EmbeddingFailure, match="TOKEN_BOUND_EXCEEDED"):
                producer.embed_text("white bookshelf")
        assert producer.accounted_usd == Decimal("0.0018")
        assert len(sdk.requests) == 1


def test_late_success_is_not_cached(
    settings: Settings, sdk: FakeClient, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    clock = [0.0]
    monkeypatch.setattr(embedding_client, "time", SimpleNamespace(monotonic=lambda: clock[0]))

    def late() -> types.EmbedContentResponse:
        clock[0] = settings.embedding_timeout_s + 1
        return _response()

    sdk.responses = [late]
    with GeminiEmbeddingProducer(settings, ImageEmbeddingCache(tmp_path)) as producer:
        with pytest.raises(EmbeddingFailure, match="DEADLINE"):
            producer.embed_image(JPEG, expected_hash=content_hash(JPEG))
        assert producer.calls[0].outcome == "DEADLINE"
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize(
    "changes",
    [
        {"embedding_dimensions": 512},
        {"embedding_max_retries": 99},
        {"embedding_timeout_s": float("nan")},
        {"embedding_spend_cap_usd": "NaN"},
        {"embedding_reservation_tokens": 100},
    ],
)
def test_settings_reject_unsupported_or_unbounded_config(changes: dict[str, object]) -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, **changes)


def test_example_env_parses_embedding_settings() -> None:
    example = Path(__file__).resolve().parents[2] / ".env.example"
    configured = Settings(_env_file=example)
    assert configured.embedding_dimensions == 768
    assert configured.embedding_model_revision == "2"
    assert configured.embedding_spend_cap_usd == Decimal("0.05")


def _timeout_ms(sdk: FakeClient) -> int | None:
    return sdk.requests[-1]["config"].http_options.timeout  # type: ignore[attr-defined,no-any-return]


def test_request_deadline_cuts_each_call_timeout(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    # Post-merge review of #44: embeddings ignored the planning request's time budget (K6).
    with GeminiEmbeddingProducer(
        settings, ImageEmbeddingCache(tmp_path), deadline=time.monotonic() + 5
    ) as producer:
        producer.embed_text("scandinavian")
    timeout = _timeout_ms(sdk)
    assert timeout is not None and 4000 < timeout <= 5000
    # Boundary: a later request deadline leaves the producer's own per-call limit in force.
    with GeminiEmbeddingProducer(
        settings, ImageEmbeddingCache(tmp_path), deadline=time.monotonic() + 1000
    ) as producer:
        producer.embed_text("scandinavian")
    own = settings.embedding_timeout_s * 1000
    timeout = _timeout_ms(sdk)
    assert timeout is not None and own - 1000 < timeout <= own


def test_preview_does_not_send_an_embedding_timeout(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    preview = settings.model_copy(update={"preview_disable_time_limits": True})
    with GeminiEmbeddingProducer(preview, ImageEmbeddingCache(tmp_path)) as producer:
        producer.embed_text("scandinavian")
    assert _timeout_ms(sdk) is None


def test_no_call_starts_after_the_request_deadline(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    with pytest.raises(EmbeddingFailure) as error:
        GeminiEmbeddingProducer(
            settings, ImageEmbeddingCache(tmp_path), deadline=time.monotonic() - 0.001
        )
    assert error.value.code == "REQUEST_DEADLINE" and sdk.requests == []


def test_call_ending_at_the_request_deadline_says_so(
    settings: Settings, sdk: FakeClient, tmp_path: Path
) -> None:
    def times_out() -> types.EmbedContentResponse:
        time.sleep(0.25)
        raise FakeError(None)  # a client-side timeout carries no HTTP status

    sdk.responses = [times_out]
    with GeminiEmbeddingProducer(
        settings, ImageEmbeddingCache(tmp_path), deadline=time.monotonic() + 0.2
    ) as producer:
        with pytest.raises(EmbeddingFailure) as error:
            producer.embed_text("scandinavian")
    assert error.value.code == "REQUEST_DEADLINE"
    # Boundary: the same failure well before any limit is still the provider's.
    sdk.responses = [FakeError(None)]
    with GeminiEmbeddingProducer(
        settings, ImageEmbeddingCache(tmp_path), deadline=time.monotonic() + 1000
    ) as producer:
        with pytest.raises(EmbeddingFailure) as error:
            producer.embed_text("scandinavian")
    assert error.value.code == "PROVIDER_ERROR"
