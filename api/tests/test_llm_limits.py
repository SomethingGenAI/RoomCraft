"""Generation input/output/time caps with fake transport; no paid requests."""

from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace

import pytest
from google.genai import types
from pydantic import ValidationError
from test_llm_client import FALLBACK, PRIMARY, Clock, api_error, make, ok, priced

from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.config import Settings
from roomcraft_api.llm_client import LLMDeadlineError, LLMRequestError
from roomcraft_api.llm_gemini import GeminiClient


def test_oversized_input_does_not_initialize_transport_or_reserve(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    created = []
    monkeypatch.setattr("roomcraft_api.llm_gemini.genai.Client", lambda **kw: created.append(kw))
    client = GeminiClient(
        Settings(_env_file=None, gemini_api_key="offline", llm_max_input_bytes=256)
    )
    ledger = PlanCostLedger(Decimal("1"))
    with pytest.raises(LLMRequestError) as error:
        client.generate("ü" * 256, purpose="agent", ledger=ledger)
    assert error.value.requests_sent == 0 and ledger.accounted_eur == 0 and created == []


@pytest.mark.parametrize("requested", [None, 65536, 100])
def test_every_call_sets_bounded_output_and_one_candidate(requested: int | None) -> None:
    client, models = make({PRIMARY: [ok("answer")]})
    config = types.GenerateContentConfig(max_output_tokens=requested, candidate_count=8)
    client.generate("hello", purpose="agent", config=config)
    sent = models.configs[0]
    assert sent.max_output_tokens == min(requested or 2048, 2048)
    assert sent.candidate_count == 1
    assert config.candidate_count == 8  # caller object is not mutated
    assert sent.http_options.retry_options.attempts == 1


def test_generation_deadline_prevents_retry_or_fallback_and_keeps_unknown_spend() -> None:
    clock = Clock()
    configs = []

    def expired(**kw: object) -> object:
        configs.append(kw["config"])
        clock.now += 12
        raise TimeoutError()

    client = GeminiClient(
        Settings(
            _env_file=None, llm_fallback_model=FALLBACK, llm_attempt_reserve_eur=Decimal("0.04")
        ),
        client=SimpleNamespace(models=SimpleNamespace(generate_content=expired)),
        clock=clock,
    )
    ledger = PlanCostLedger(Decimal("1"))
    with pytest.raises(LLMDeadlineError) as error:
        client.generate(
            "hello",
            purpose="agent",
            ledger=ledger,
            deadline=clock.now + 12,
        )
    assert len(configs) == 1 and configs[0].http_options.timeout == 12_000
    assert error.value.requests_sent == 1 and ledger.accounted_eur == Decimal("0.04")
    assert ledger.entries[0].basis == "conservative_reservation"


@pytest.mark.parametrize("extra_delay_s", [0.0, 0.001])
def test_busy_retry_rechecks_remaining_timeout_after_backoff(extra_delay_s: float) -> None:
    clock = Clock()
    configs = []

    def answer(**kw: object) -> object:
        configs.append(kw["config"])
        if len(configs) == 1:
            clock.now += 0.5
            raise api_error(503, "UNAVAILABLE")
        return ok("answer")

    def backoff(delay: float) -> None:
        clock.sleep(delay + extra_delay_s)

    client = GeminiClient(
        Settings(_env_file=None, llm_attempt_reserve_eur=Decimal("0.04")),
        client=SimpleNamespace(models=SimpleNamespace(generate_content=answer)),
        clock=clock,
        sleep=backoff,
    )
    ledger = PlanCostLedger(Decimal("1"))
    deadline = clock.now + 11.5  # first attempt costs 0.5 seconds; planned backoff costs 1 second
    if extra_delay_s:
        with pytest.raises(LLMDeadlineError) as error:
            client.generate("hello", purpose="agent", ledger=ledger, deadline=deadline)
        assert error.value.requests_sent == 1 and ledger.accounted_eur == Decimal("0.04")
        assert [c.http_options.timeout for c in configs] == [11_500]
    else:
        client.generate("hello", purpose="agent", ledger=ledger, deadline=deadline)
        assert [c.http_options.timeout for c in configs] == [11_500, 10_000]
    assert len(ledger.entries) == len(configs)


@pytest.mark.parametrize("remaining_s", [3.0, 10.0, 80.0])
def test_slow_primary_keeps_fallback_allowance_within_request_deadline(remaining_s: float) -> None:
    clock = Clock()
    sent = []

    def answer(**kwargs: object) -> object:
        sent.append(kwargs)
        if len(sent) == 1:
            clock.now += 30
            raise api_error(504, "DEADLINE_EXCEEDED")
        return ok("fallback answer")

    client = GeminiClient(
        Settings(_env_file=None, llm_fallback_model=FALLBACK),
        client=SimpleNamespace(models=SimpleNamespace(generate_content=answer)),
        clock=clock,
    )
    priced(client)
    ledger = PlanCostLedger(Decimal("1"))
    deadline = clock.now + 30 + remaining_s
    if remaining_s == 3:
        with pytest.raises(LLMDeadlineError) as error:
            client.generate("hello", purpose="edit", ledger=ledger, deadline=deadline)
        assert error.value.requests_sent == 1 and ledger.accounted_eur == Decimal("0.01")
        assert [s["model"] for s in sent] == [PRIMARY]
    else:
        result = client.generate("hello", purpose="edit", ledger=ledger, deadline=deadline)
        assert result.used_fallback and [s["model"] for s in sent] == [PRIMARY, FALLBACK]
        assert sent[1]["config"].http_options.timeout == min(remaining_s, 30) * 1000
    assert len(ledger.entries) == len(sent)


def test_configured_timeout_must_allow_an_attempt(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_TIMEOUT_S", "9.999")
    with pytest.raises(ValidationError, match="llm_timeout_s"):
        Settings(_env_file=None)
    monkeypatch.setenv("LLM_TIMEOUT_S", "10")
    assert Settings(_env_file=None).llm_timeout_s == 10


@pytest.mark.parametrize("deadline_s", [None, 100])
def test_caller_timeout_below_minimum_sends_and_reserves_nothing(deadline_s: int | None) -> None:
    clock = Clock()
    client, models = make({PRIMARY: [ok("unused")]}, clock=clock)
    ledger = PlanCostLedger(Decimal("1"))
    with pytest.raises(LLMDeadlineError) as error:
        priced(client).generate(
            "hello",
            purpose="agent",
            config=types.GenerateContentConfig(http_options=types.HttpOptions(timeout=9_999)),
            ledger=ledger,
            deadline=None if deadline_s is None else clock.now + deadline_s,
        )
    assert error.value.requests_sent == 0 and not models.calls and not clock.sleeps
    assert ledger.accounted_eur == 0 and not ledger.entries


def test_caller_http_limits_preserve_headers_without_raising_timeout_or_sdk_retries() -> None:
    clock = Clock()
    client, models = make({PRIMARY: [ok("answer")]}, clock=clock)
    config = types.GenerateContentConfig(
        http_options=types.HttpOptions(
            timeout=60000,
            headers={"x-test": "kept"},
            retry_options=types.HttpRetryOptions(attempts=9),
        )
    )
    client.generate("hello", purpose="edit", config=config, deadline=clock.now + 100)
    options = models.configs[0].http_options
    assert options.timeout == 30000 and options.retry_options.attempts == 1
    assert options.headers == {"x-test": "kept"}
    assert config.http_options.timeout == 60000 and config.http_options.retry_options.attempts == 9


def test_binary_thought_signature_is_preserved_by_input_size_check() -> None:
    client, models = make({PRIMARY: [ok("answer")]})
    content = types.Content(
        role="model", parts=[types.Part(text="answer", thought_signature=b"\xff\xfe\x00")]
    )
    client.generate([content], purpose="agent")
    assert models.calls == [PRIMARY] and content.parts[0].thought_signature == b"\xff\xfe\x00"


def test_cut_off_function_calls_do_not_complete_an_agent_proposal() -> None:
    from test_agent_loop import PREFS, SELECT, ScriptedModel

    from roomcraft_api.agent_loop import run_agent_round
    from roomcraft_api.agent_tools import ToolDispatcher, TurnState

    incomplete = SELECT.model_copy(update={"will_continue": True})
    model = ScriptedModel([[incomplete, PREFS]], finish="MAX_TOKENS")
    state = TurnState(seen_product_ids={"desk-1"})
    result = run_agent_round(
        model, ToolDispatcher(state), "system", settings=Settings(_env_file=None)
    )
    assert result.stop_reason == "incomplete" and state.selection is None


def test_local_generation_input_limit_is_incomplete_not_provider_outage() -> None:
    from roomcraft_api.agent_loop import run_agent_round
    from roomcraft_api.agent_tools import ToolDispatcher, TurnState

    client = GeminiClient(Settings(_env_file=None, llm_max_input_bytes=256))
    result = run_agent_round(
        client, ToolDispatcher(TurnState()), "system", settings=Settings(_env_file=None)
    )
    assert result.stop_reason == "input_limit" and not result.complete and result.llm_results == []


def test_embedding_calls_share_operation_deadline_without_reset(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    from test_embedding_provider import FakeClient

    from roomcraft_api import embedding_client, embedding_gemini
    from roomcraft_api.embedding_provider import EmbeddingFailure, GeminiEmbeddingProducer
    from roomcraft_api.embeddings import ImageEmbeddingCache

    clock = [1000.0]
    sdk = FakeClient()
    initial_options = []

    def client(**kwargs: object) -> FakeClient:
        initial_options.append(kwargs["http_options"])
        return sdk

    monkeypatch.setattr(embedding_gemini.genai, "Client", client)
    monkeypatch.setattr(embedding_client, "time", SimpleNamespace(monotonic=lambda: clock[0]))
    settings = Settings(
        _env_file=None,
        gemini_api_key="offline",
        embedding_model="synthetic-embedding-test",
        embedding_model_revision="test",
    )
    with GeminiEmbeddingProducer(
        settings, ImageEmbeddingCache(tmp_path), deadline=1002
    ) as producer:
        assert initial_options[0].timeout == 2000
        clock[0] = 1001
        producer.embed_text("first")
        assert sdk.requests[0]["config"].http_options.timeout == 1000
        clock[0] = 1003
        with pytest.raises(EmbeddingFailure, match="DEADLINE"):
            producer.embed_text("second")
        assert len(sdk.requests) == 1
    assert sdk.closed
