"""Fallback rules of the Gemini client, with a fake SDK client (no key, network or cost)."""

from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from google.genai import _extra_utils, errors, types

from roomcraft_api.api_cost import PlanCostLedger
from roomcraft_api.config import Settings
from roomcraft_api.llm_client import (
    MIN_ATTEMPT_S,
    GeminiClient,
    LLMConfigError,
    LLMDeadlineError,
    LLMRequestError,
    LLMSpendLimitError,
    LLMUnavailableError,
    plan_cost_ledger,
)

PRIMARY = "gemini-3.8-flash"
FALLBACK = "gemini-3.1-flash-lite"


def api_error(code: int, status: str) -> errors.APIError:
    cls = errors.ServerError if code >= 500 else errors.ClientError
    return cls(code, {"error": {"code": code, "message": "test", "status": status}})


class FakeModels:
    """Returns or raises the scripted outcome for each model, in call order."""

    def __init__(self, script: dict[str, list[Any]]) -> None:
        self.script = script
        self.calls: list[str] = []
        self.configs: list[object] = []

    def generate_content(self, *, model: str, contents: object, config: object = None) -> object:
        self.calls.append(model)
        self.configs.append(config)
        outcome = self.script[model].pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome


def ok(text: str) -> SimpleNamespace:
    usage = SimpleNamespace(
        prompt_token_count=100,
        cached_content_token_count=None,
        candidates_token_count=20,
        thoughts_token_count=5,
        tool_use_prompt_token_count=7,
    )
    parts = [SimpleNamespace(text="thinking...", thought=True), SimpleNamespace(text=text)]
    candidate = SimpleNamespace(
        finish_reason=types.FinishReason.STOP, content=SimpleNamespace(parts=parts)
    )
    # No `.text` attribute: the client must read text parts, not the SDK's warning property.
    return SimpleNamespace(usage_metadata=usage, candidates=[candidate])


class Clock:
    def __init__(self) -> None:
        self.now = 1000.0
        self.sleeps: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.sleeps.append(seconds)
        self.now += seconds


def make(
    script: dict[str, list[Any]],
    retries: int = 2,
    cooldown_s: float = 60.0,
    clock: Clock | None = None,
) -> tuple[GeminiClient, FakeModels]:
    settings = Settings(
        _env_file=None,
        gemini_api_key="test-key",
        llm_model=PRIMARY,
        llm_fallback_model=FALLBACK,
        llm_max_retries=retries,
    )
    models = FakeModels(script)
    clock = clock or Clock()
    client = GeminiClient(
        settings,
        client=SimpleNamespace(models=models),
        sleep=clock.sleep,
        cooldown_s=cooldown_s,
        clock=clock,
    )
    return client, models


def test_primary_answers_without_fallback() -> None:
    client, models = make({PRIMARY: [ok("hi")]})
    result = client.generate("hello", purpose="agent")
    assert (result.text, result.model, result.used_fallback) == ("hi", PRIMARY, False)
    assert result.usage.prompt_tokens == 100
    assert result.usage.output_tokens == 20
    assert result.usage.thinking_tokens == 5
    assert result.usage.tool_use_prompt_tokens == 7
    assert result.finish_reason == "STOP"
    assert models.calls == [PRIMARY]


def test_function_call_turn_has_no_text_and_skips_thoughts() -> None:
    call_part = SimpleNamespace(text=None, function_call=SimpleNamespace(name="search_catalog"))
    response = ok("unused")
    response.candidates[0].content.parts = [SimpleNamespace(text="plan", thought=True), call_part]
    client, _ = make({PRIMARY: [response]})
    assert client.generate("hello", purpose="agent").text is None


def test_cut_off_answer_reports_finish_reason() -> None:
    response = ok("partial")
    response.candidates[0].finish_reason = types.FinishReason.MAX_TOKENS
    client, _ = make({PRIMARY: [response]})
    assert client.generate("hello", purpose="agent").finish_reason == "MAX_TOKENS"


def test_retry_on_same_model_before_fallback() -> None:
    client, models = make({PRIMARY: [api_error(503, "UNAVAILABLE"), ok("second try")]})
    result = client.generate("hello", purpose="agent")
    assert result.model == PRIMARY and not result.used_fallback
    assert models.calls == [PRIMARY, PRIMARY]


@pytest.mark.parametrize(
    "slow_error", [httpx.ReadTimeout("slow"), api_error(504, "DEADLINE_EXCEEDED")]
)
def test_slow_failure_switches_to_flash_lite_without_retry(slow_error: Exception) -> None:
    # Seen live on 26 Nov 2026: gemini-3.8-flash returned 504 after ~29 s three times in a row.
    client, models = make({PRIMARY: [slow_error], FALLBACK: [ok("from lite")]})
    result = client.generate("hello", purpose="wish_extraction")
    assert (result.model, result.used_fallback) == (FALLBACK, True)
    assert len(result.failed_attempts) == 1
    assert models.calls == [PRIMARY, FALLBACK]


def test_busy_errors_use_all_retries_then_fall_back() -> None:
    busy = [api_error(503, "UNAVAILABLE") for _ in range(3)]
    client, models = make({PRIMARY: busy, FALLBACK: [ok("from lite")]})
    result = client.generate("hello", purpose="agent")
    assert result.model == FALLBACK
    assert models.calls == [PRIMARY] * 3 + [FALLBACK]


def test_slow_on_both_models_costs_at_most_two_timeouts() -> None:
    script = {PRIMARY: [httpx.ReadTimeout("slow")], FALLBACK: [httpx.ReadTimeout("slow")]}
    client, models = make(script)
    with pytest.raises(LLMUnavailableError) as info:
        client.generate("hello", purpose="edit")
    assert len(info.value.attempts) == 2
    assert models.calls == [PRIMARY, FALLBACK]


def test_rate_limit_counts_as_connection_problem() -> None:
    client, _ = make({PRIMARY: [api_error(429, "RESOURCE_EXHAUSTED")], FALLBACK: [ok("x")]}, 0)
    assert client.generate("hello", purpose="agent").used_fallback


@pytest.mark.parametrize("code,status", [(400, "INVALID_ARGUMENT"), (403, "PERMISSION_DENIED")])
def test_rejected_request_does_not_fall_back(code: int, status: str) -> None:
    client, models = make({PRIMARY: [api_error(code, status)], FALLBACK: [ok("never")]})
    with pytest.raises(LLMRequestError):
        client.generate("hello", purpose="agent")
    assert models.calls == [PRIMARY]


def test_all_models_unreachable_raises_unknown_outcome() -> None:
    script = {PRIMARY: [httpx.ConnectError("down")] * 3, FALLBACK: [httpx.ConnectError("down")] * 3}
    client, models = make(script)
    with pytest.raises(LLMUnavailableError) as info:
        client.generate("hello", purpose="agent")
    assert len(info.value.attempts) == 6
    assert models.calls == [PRIMARY] * 3 + [FALLBACK] * 3


def test_model_override_for_pro_keeps_connection_fallback() -> None:
    client, _ = make({})
    assert client.models_in_order("gemini-pro-test") == ["gemini-pro-test", FALLBACK]
    assert client.models_in_order() == [PRIMARY, FALLBACK]


def test_no_fallback_configured() -> None:
    settings = Settings(_env_file=None, gemini_api_key="k", llm_fallback_model=None)
    assert GeminiClient(settings, client=object()).models_in_order() == [settings.llm_model]


def test_missing_key_is_a_clear_error() -> None:
    client = GeminiClient(Settings(_env_file=None, gemini_api_key=None))
    with pytest.raises(LLMConfigError, match="GEMINI_API_KEY"):
        _ = client.client


def test_missing_key_through_generate_is_config_error_not_rejection() -> None:
    client = GeminiClient(Settings(_env_file=None, gemini_api_key=None), sleep=lambda _: None)
    with pytest.raises(LLMConfigError, match="GEMINI_API_KEY"):
        client.generate("hello", purpose="agent")


def _python_tool(order: str) -> str:
    """A Python callable; the SDK would run it by itself if automatic calling were on."""
    raise AssertionError("must never run")


@pytest.mark.parametrize(
    "config",
    [
        None,
        {"tools": [_python_tool]},
        {"tools": [_python_tool], "automatic_function_calling": {"disable": False}},
        types.GenerateContentConfig(temperature=0.2, tools=[_python_tool]),
    ],
)
def test_automatic_function_calling_is_always_off(config: object) -> None:
    # Tutorial 07: the model only proposes tool calls; the orchestrator's dispatcher decides.
    client, models = make({PRIMARY: [ok("x")]})
    client.generate("hello", purpose="agent", config=config)
    sent = models.configs[0]
    assert isinstance(sent, types.GenerateContentConfig)
    assert _extra_utils.should_disable_afc(sent)  # the SDK's own check
    if isinstance(config, types.GenerateContentConfig):
        assert sent.temperature == 0.2  # other settings are kept


def test_configured_thinking_level_preserves_tools_and_output_bound() -> None:
    client, models = make({PRIMARY: [ok("complete")]})
    client.settings = Settings(_env_file=None, gemini_api_key="test-key", llm_thinking_level="low")
    client.generate(
        "hello",
        purpose="agent",
        config=types.GenerateContentConfig(tools=[_python_tool], max_output_tokens=8192),
    )
    sent = models.configs[0]
    assert sent.thinking_config.thinking_level == types.ThinkingLevel.LOW
    assert sent.max_output_tokens == 2048
    assert sent.tools and _extra_utils.should_disable_afc(sent)


def test_unset_thinking_level_preserves_caller_configuration() -> None:
    client, models = make({PRIMARY: [ok("complete")]})
    client.generate(
        "hello",
        purpose="agent",
        config=types.GenerateContentConfig(
            thinking_config=types.ThinkingConfig(thinking_level=types.ThinkingLevel.MEDIUM)
        ),
    )
    assert models.configs[0].thinking_config.thinking_level == types.ThinkingLevel.MEDIUM


# --- cooldown of the primary after an outage (K6: one timeout per outage, not per turn) ------


def test_after_a_timeout_the_next_call_goes_to_flash_lite_first() -> None:
    clock = Clock()
    script = {PRIMARY: [httpx.ReadTimeout("slow")], FALLBACK: [ok("a"), ok("b")]}
    client, models = make(script, clock=clock)
    client.generate("turn 1", purpose="agent")
    clock.now += 30
    second = client.generate("turn 2", purpose="agent")
    assert models.calls == [PRIMARY, FALLBACK, FALLBACK]
    assert second.used_fallback and not second.failed_attempts


def test_primary_is_tried_again_after_the_cooldown() -> None:
    clock = Clock()
    script = {PRIMARY: [httpx.ReadTimeout("slow"), ok("back")], FALLBACK: [ok("a")]}
    client, models = make(script, clock=clock)
    client.generate("turn 1", purpose="agent")
    clock.now += 61
    result = client.generate("turn 2", purpose="agent")
    assert (result.model, result.used_fallback) == (PRIMARY, False)
    assert models.calls == [PRIMARY, FALLBACK, PRIMARY]


def test_during_cooldown_primary_still_backs_up_a_failing_fallback() -> None:
    clock = Clock()
    script = {
        PRIMARY: [httpx.ReadTimeout("slow"), ok("primary")],
        FALLBACK: [ok("a"), httpx.ReadTimeout("slow")],
    }
    client, models = make(script, clock=clock)
    client.generate("turn 1", purpose="agent")
    result = client.generate("turn 2", purpose="agent")
    assert result.model == PRIMARY
    assert models.calls == [PRIMARY, FALLBACK, FALLBACK, PRIMARY]


def test_busy_primary_also_cools_down() -> None:
    busy = [api_error(503, "UNAVAILABLE") for _ in range(3)]
    client, models = make({PRIMARY: busy, FALLBACK: [ok("a"), ok("b")]})
    client.generate("turn 1", purpose="agent")
    client.generate("turn 2", purpose="agent")
    assert models.calls == [PRIMARY] * 3 + [FALLBACK, FALLBACK]


def test_cooldown_zero_disables_it() -> None:
    script = {PRIMARY: [httpx.ReadTimeout("slow"), ok("p")], FALLBACK: [ok("a")]}
    client, models = make(script, cooldown_s=0)
    client.generate("turn 1", purpose="agent")
    client.generate("turn 2", purpose="agent")
    assert models.calls == [PRIMARY, FALLBACK, PRIMARY]


def test_cooldown_is_per_model_so_pro_override_is_unaffected() -> None:
    client, _ = make({PRIMARY: [httpx.ReadTimeout("slow")], FALLBACK: [ok("a")]})
    client.generate("turn 1", purpose="agent")
    assert client.models_in_order() == [FALLBACK, PRIMARY]
    assert client.models_in_order("gemini-pro-test") == ["gemini-pro-test", FALLBACK]


# --- the SDK's real transport library is httpx2, not httpx -------------------------------

httpx2 = pytest.importorskip("httpx2")


@pytest.mark.parametrize(
    "error",
    [httpx2.ReadTimeout("slow"), httpx2.ConnectTimeout("slow"), httpx2.WriteTimeout("slow")],
)
def test_httpx2_timeouts_switch_to_flash_lite(error: Exception) -> None:
    client, models = make({PRIMARY: [error], FALLBACK: [ok("lite")]})
    result = client.generate("hello", purpose="agent")
    assert (result.model, result.used_fallback) == (FALLBACK, True)
    assert models.calls == [PRIMARY, FALLBACK]


def test_httpx2_connection_error_is_retried_then_falls_back() -> None:
    down = [httpx2.ConnectError("down") for _ in range(3)]
    client, models = make({PRIMARY: down, FALLBACK: [ok("lite")]})
    assert client.generate("hello", purpose="agent").used_fallback
    assert models.calls == [PRIMARY] * 3 + [FALLBACK]


def test_client_module_does_not_import_httpx_directly() -> None:
    import ast
    import inspect

    import roomcraft_api.llm_client as module

    tree = ast.parse(inspect.getsource(module))
    imported = {
        alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.Import | ast.ImportFrom)
        for alias in getattr(node, "names", [])
    }
    imported |= {
        node.module for node in ast.walk(tree) if isinstance(node, ast.ImportFrom) and node.module
    }
    assert "httpx" not in imported and "httpx2" not in imported


def test_prompt_id_is_kept_on_the_result() -> None:
    client, _ = make({PRIMARY: [ok("x")]})
    assert client.generate("hi", purpose="agent", prompt_id="agent_system.v1").prompt_id == (
        "agent_system.v1"
    )


# --- API spend ledger (ROO-109, Dennis's PR31 R2) -----------------------------------------


def ledger(cap: str) -> PlanCostLedger:
    return PlanCostLedger(Decimal(cap))


def priced(client: GeminiClient, reserve: str = "0.01") -> GeminiClient:
    """Configure the per-attempt bound and prices (EUR per million tokens)."""
    client.settings = client.settings.model_copy(
        update={
            "llm_attempt_reserve_eur": Decimal(reserve),
            "llm_price_input_eur_per_mtok": 1.0,
            "llm_price_output_eur_per_mtok": 4.0,
        }
    )
    return client


def test_exhausted_allowance_sends_no_request() -> None:
    client, models = make({PRIMARY: [ok("hi")]})
    with pytest.raises(LLMSpendLimitError) as caught:
        priced(client).generate("hello", purpose="agent", ledger=ledger("0"))
    assert caught.value.sent is False
    assert models.calls == []


def test_missing_attempt_bound_blocks_paid_calls() -> None:
    client, models = make({PRIMARY: [ok("hi")]})
    with pytest.raises(LLMConfigError, match="LLM_ATTEMPT_RESERVE_EUR"):
        client.generate("hello", purpose="agent", ledger=ledger("1"))
    assert models.calls == []


def test_answered_call_settles_to_reported_cost() -> None:
    client, _ = make({PRIMARY: [ok("hi")]})
    spend = ledger("1")
    priced(client).generate("hello", purpose="agent", ledger=spend)
    # (100 prompt + 7 tool-use) * 1.0 + (20 output + 5 thinking) * 4.0, per million tokens
    assert spend.accounted_eur == Decimal("0.000207")
    assert [e.basis for e in spend.entries] == ["reported_usage"]


def test_missing_usage_keeps_the_reservation() -> None:
    response = ok("hi")
    response.usage_metadata = None
    client, _ = make({PRIMARY: [response]})
    spend = ledger("1")
    priced(client).generate("hello", purpose="agent", ledger=spend)
    assert spend.accounted_eur == Decimal("0.01")
    assert [e.basis for e in spend.entries] == ["conservative_reservation"]


def test_every_busy_retry_reserves_and_cannot_bypass_the_cap() -> None:
    busy = api_error(503, "UNAVAILABLE")
    client, models = make({PRIMARY: [busy, busy, ok("late")], FALLBACK: [ok("unused")]})
    spend = ledger("0.02")  # room for two attempts of 0.01
    with pytest.raises(LLMSpendLimitError) as caught:
        priced(client).generate("hello", purpose="agent", ledger=spend)
    assert caught.value.sent is False
    assert models.calls == [PRIMARY, PRIMARY]  # the third attempt was never sent
    assert spend.accounted_eur == Decimal("0.02")  # failed calls keep their reservation


def test_fallback_attempt_reserves_from_the_same_ledger() -> None:
    client, models = make({PRIMARY: [api_error(504, "DEADLINE_EXCEEDED")], FALLBACK: [ok("hi")]})
    spend = ledger("1")
    result = priced(client).generate("hello", purpose="agent", ledger=spend)
    assert (models.calls, result.used_fallback) == ([PRIMARY, FALLBACK], True)
    assert len(spend.entries) == 2
    assert spend.entries[0].basis == "conservative_reservation"  # the timed-out primary


def test_overrun_after_answer_keeps_it_and_blocks_further_calls() -> None:
    client, models = make({PRIMARY: [ok("hi"), ok("unused")]})
    spend = ledger("0.0002")  # the reservation fits, the reported cost (0.000207) does not
    result = priced(client, reserve="0.0001").generate("hello", purpose="agent", ledger=spend)
    assert result.text == "hi"  # already paid for, so it is not thrown away
    assert spend.accounted_eur == Decimal("0.000207")  # the overrun stays charged
    with pytest.raises(LLMSpendLimitError) as caught:  # and nothing further is allowed
        client.generate("again", purpose="agent", ledger=spend)
    assert caught.value.sent is False
    assert models.calls == [PRIMARY]


def test_embedding_spend_reduces_the_generation_allowance() -> None:
    client, models = make({PRIMARY: [ok("hi")]})
    spend = ledger("0.015")
    spend.reserve("embedding", Decimal("0.01"))  # e.g. a catalogue query on the same request
    with pytest.raises(LLMSpendLimitError):
        priced(client).generate("hello", purpose="agent", ledger=spend)
    assert models.calls == []


def test_ledger_bound_client_charges_every_call() -> None:
    client, models = make({PRIMARY: [ok("a"), ok("b")]})
    spend = ledger("1")
    bound = priced(client).with_ledger(spend)
    bound.generate("one", purpose="agent")
    bound.generate("two", purpose="agent")
    assert len(spend.entries) == 2 and models.calls == [PRIMARY, PRIMARY]


def test_plan_cost_ledger_uses_the_session_cap() -> None:
    settings = Settings(_env_file=None, session_spend_cap_eur=0.5)
    assert plan_cost_ledger(settings).cap_eur == Decimal("0.5")
    assert plan_cost_ledger(settings.model_copy(update={"session_spend_cap_eur": 0})).cap_eur == 0


# --- per-call timeout bounded by the request's deadline (K6, Ishani's #36 follow-up) ------


def sent_timeout_ms(config: object) -> int | None:
    options = getattr(config, "http_options", None)
    return None if options is None else options.timeout


def test_far_deadline_keeps_the_client_timeout() -> None:
    clock = Clock()
    client, models = make({PRIMARY: [ok("hi")]}, clock=clock)
    client.generate("hello", purpose="agent", deadline=clock.now + 100)
    assert sent_timeout_ms(models.configs[0]) == 30_000


@pytest.mark.parametrize(("keep_llm_timeout", "milliseconds"), [(False, None), (True, 30_000)])
def test_preview_can_keep_the_gemini_timeout_without_an_overall_deadline(
    monkeypatch: pytest.MonkeyPatch, keep_llm_timeout: bool, milliseconds: int | None
) -> None:
    client, models = make({PRIMARY: [ok("hi")]})
    preview = Settings(
        _env_file=None,
        gemini_api_key="test-key",
        llm_model=PRIMARY,
        preview_disable_time_limits=True,
        preview_keep_llm_timeout=keep_llm_timeout,
    )

    def fake_sdk(*, api_key: str, http_options: types.HttpOptions) -> object:
        assert api_key == "test-key"
        assert http_options.timeout == milliseconds
        assert http_options.headers is None
        return client.client

    monkeypatch.setattr("roomcraft_api.llm_client.genai.Client", fake_sdk)

    assert GeminiClient(preview).generate("hello", purpose="agent").text == "hi"
    assert sent_timeout_ms(models.configs[0]) == milliseconds


@pytest.mark.parametrize(("remaining_s", "timeout_ms"), [(12.5, 12_500), (10, 10_000)])
def test_near_deadline_cuts_the_call_timeout_to_the_time_left(
    remaining_s: float, timeout_ms: int
) -> None:
    clock = Clock()
    client, models = make({PRIMARY: [ok("hi")]}, clock=clock)
    client.generate("hello", purpose="agent", deadline=clock.now + remaining_s)
    assert client.settings.llm_timeout_s == 30
    assert sent_timeout_ms(models.configs[0]) == timeout_ms
    assert models.configs[0].http_options.headers is None


def test_too_little_time_left_sends_and_reserves_nothing() -> None:
    clock = Clock()
    client, models = make({PRIMARY: [ok("hi")]}, clock=clock)
    spend = ledger("1")
    with pytest.raises(LLMDeadlineError) as caught:
        priced(client).generate(
            "hello", purpose="agent", ledger=spend, deadline=clock.now + MIN_ATTEMPT_S / 2
        )
    assert caught.value.requests_sent == 0
    assert models.calls == [] and not spend.entries


def test_cut_short_timeout_stops_without_fallback_or_cooldown() -> None:
    # The model was only given the time left, so its timeout says nothing about the model.
    clock = Clock()
    client, models = make(
        {PRIMARY: [httpx.ReadTimeout("slow")], FALLBACK: [ok("unused")]}, clock=clock
    )
    with pytest.raises(LLMDeadlineError) as caught:
        client.generate("hello", purpose="agent", deadline=clock.now + 12)
    assert caught.value.requests_sent == 1
    assert models.calls == [PRIMARY]
    assert not client.is_cooling_down(PRIMARY)


def test_full_length_timeout_still_switches_to_the_fallback() -> None:
    clock = Clock()
    client, models = make(
        {PRIMARY: [httpx.ReadTimeout("slow")], FALLBACK: [ok("from lite")]}, clock=clock
    )
    result = client.generate("hello", purpose="agent", deadline=clock.now + 100)
    assert (models.calls, result.used_fallback) == ([PRIMARY, FALLBACK], True)
    assert sent_timeout_ms(models.configs[1]) == 30_000


def test_busy_retry_backoff_does_not_run_past_the_deadline() -> None:
    clock = Clock()
    busy = api_error(503, "UNAVAILABLE")
    client, models = make({PRIMARY: [busy, ok("late")], FALLBACK: [ok("unused")]}, clock=clock)
    with pytest.raises(LLMDeadlineError) as caught:
        # The first attempt runs, but a one-second backoff would leave only 9.5 seconds.
        client.generate("hello", purpose="agent", deadline=clock.now + 10.5)
    assert caught.value.requests_sent == 1
    assert models.calls == [PRIMARY]


def test_caller_http_options_are_kept_when_the_timeout_is_cut() -> None:
    clock = Clock()
    client, models = make({PRIMARY: [ok("hi")]}, clock=clock)
    config = types.GenerateContentConfig(
        http_options=types.HttpOptions(headers={"x-test": "1"}), temperature=0.2
    )
    client.generate("hello", purpose="agent", config=config, deadline=clock.now + 18)
    sent = models.configs[0]
    assert sent.http_options.timeout == 18_000
    assert sent.http_options.headers == {"x-test": "1"}
    assert sent.temperature == 0.2
    assert config.http_options.timeout is None  # the caller's config is not changed


def test_ledger_bound_client_passes_the_deadline() -> None:
    clock = Clock()
    client, models = make({PRIMARY: [ok("hi")]}, clock=clock)
    bound = priced(client).with_ledger(ledger("1"))
    bound.generate("hello", purpose="agent", deadline=clock.now + 14)
    assert sent_timeout_ms(models.configs[0]) == 14_000
