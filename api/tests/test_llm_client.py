"""Fallback rules of the Gemini client, with a fake SDK client (no key, network or cost)."""

from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from google.genai import _extra_utils, errors, types

from roomcraft_api.config import Settings
from roomcraft_api.llm_client import (
    GeminiClient,
    LLMConfigError,
    LLMRequestError,
    LLMResponseError,
    LLMUnavailableError,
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

    def __call__(self) -> float:
        return self.now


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
    client = GeminiClient(
        settings,
        client=SimpleNamespace(models=models),
        sleep=lambda _: None,
        cooldown_s=cooldown_s,
        clock=clock or Clock(),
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


# --- embeddings: gemini-embedding-2, retries but no fallback model -------------------------


class FakeEmbedModels:
    def __init__(self, script: list[Any]) -> None:
        self.script = script
        self.calls: list[tuple[str, int]] = []

    def embed_content(self, *, model: str, contents: list[Any], config: object = None) -> object:
        self.calls.append((model, len(contents)))
        outcome = self.script.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        if outcome == "echo":
            vectors = [[float(i + 1), 0.0] for i in range(len(contents))]
        else:
            vectors = outcome
        embeddings = [SimpleNamespace(values=v) for v in vectors]
        return SimpleNamespace(
            embeddings=embeddings, usage_metadata=SimpleNamespace(prompt_token_count=9)
        )


def make_embedder(script: list[Any]) -> tuple[GeminiClient, FakeEmbedModels]:
    settings = Settings(
        _env_file=None,
        gemini_api_key="k",
        embedding_model="gemini-embedding-2",
        llm_fallback_model=FALLBACK,
        llm_max_retries=2,
    )
    models = FakeEmbedModels(script)
    client = GeminiClient(
        settings, client=SimpleNamespace(models=models), sleep=lambda _: None, cooldown_s=60
    )
    return client, models


def test_embed_returns_one_vector_per_text_in_order() -> None:
    client, models = make_embedder(["echo"])
    result = client.embed(["a", "b", "c"], purpose="style_index")
    assert result.vectors == [[1.0, 0.0], [2.0, 0.0], [3.0, 0.0]]
    assert (result.model, result.prompt_tokens) == ("gemini-embedding-2", 9)
    # One Content per text: a plain list of strings would be merged into one vector.
    assert models.calls == [("gemini-embedding-2", 3)]


def test_embed_never_falls_back_to_another_model() -> None:
    client, models = make_embedder([api_error(503, "UNAVAILABLE")] * 3)
    with pytest.raises(LLMUnavailableError):
        client.embed(["a"], purpose="style_query")
    assert [m for m, _ in models.calls] == ["gemini-embedding-2"] * 3


def test_embed_slow_failure_is_not_retried() -> None:
    client, models = make_embedder([httpx.ReadTimeout("slow")])
    with pytest.raises(LLMUnavailableError):
        client.embed(["a"], purpose="style_query")
    assert len(models.calls) == 1


def test_embed_busy_then_ok() -> None:
    client, _ = make_embedder([api_error(429, "RESOURCE_EXHAUSTED"), "echo"])
    assert len(client.embed(["a"], purpose="style_query").failed_attempts) == 1


@pytest.mark.parametrize("vectors", [[[1.0]], [[1.0], []], []])
def test_embed_wrong_number_of_vectors_is_an_error(vectors: list[list[float]]) -> None:
    client, _ = make_embedder([vectors])
    with pytest.raises(LLMResponseError):
        client.embed(["a", "b"], purpose="style_index")


def test_embed_rejected_request_and_empty_input() -> None:
    client, models = make_embedder([api_error(400, "INVALID_ARGUMENT")])
    with pytest.raises(LLMRequestError):
        client.embed(["a"], purpose="style_index")
    assert client.embed([], purpose="style_index").vectors == []
    assert len(models.calls) == 1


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


def test_httpx2_embed_timeout_is_unavailable_not_rejected() -> None:
    client, _ = make_embedder([httpx2.ReadTimeout("slow")])
    with pytest.raises(LLMUnavailableError):
        client.embed(["a"], purpose="style_query")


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
