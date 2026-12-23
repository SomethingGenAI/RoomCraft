"""Bedrock Converse client: request shape, parsing and the shared fallback rules. No network."""

from decimal import Decimal
from typing import Any

import boto3
import pytest
from botocore.awsrequest import AWSPreparedRequest, AWSResponse
from botocore.exceptions import ClientError, EndpointConnectionError, ReadTimeoutError
from botocore.stub import ANY, Stubber

from roomcraft_api import llm_bedrock
from roomcraft_api.config import Settings
from roomcraft_api.llm_bedrock import BedrockClient
from roomcraft_api.llm_client import (
    LLMConfigError,
    LLMDeadlineError,
    LLMRequestError,
    LLMUnavailableError,
    plan_cost_ledger,
)
from roomcraft_api.llm_factory import make_llm_client
from roomcraft_api.llm_messages import GenerationConfig, Message, ToolResult, ToolSpec

HAIKU = "eu.anthropic.claude-haiku-5-5"
LUNA = "global.openai.gpt-5.6-luna"
TERRA = "global.openai.gpt-5.6-terra"
SONNET = "eu.anthropic.claude-sonnet-5-5"
TOOL = ToolSpec(
    "pick",
    "Pick an item.",
    {"type": "object", "properties": {"item": {"type": "string"}}, "required": ["item"]},
)


def answer(*blocks: dict[str, Any], stop: str = "end_turn") -> dict[str, Any]:
    return {
        "output": {"message": {"role": "assistant", "content": list(blocks)}},
        "stopReason": stop,
        "usage": {"inputTokens": 100, "outputTokens": 20, "totalTokens": 120},
        "metrics": {"latencyMs": 5},
    }


def client_error(code: str, status: int = 400) -> ClientError:
    return ClientError(
        {
            "Error": {"Code": code, "Message": "test"},
            "ResponseMetadata": {"HTTPStatusCode": status},
        },
        "Converse",
    )


class FakeRuntime:
    """Plays scripted outcomes per model and records what was sent."""

    def __init__(self, script: dict[str, list[Any]]) -> None:
        self.script = script
        self.sent: list[dict[str, Any]] = []
        self.closed = False

    def converse(self, **params: object) -> dict[str, Any]:
        self.sent.append(params)
        outcome = self.script[params["modelId"]].pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    def close(self) -> None:
        self.closed = True


def make(
    monkeypatch: pytest.MonkeyPatch,
    script: dict[str, list[Any]],
    **settings: object,
) -> tuple[BedrockClient, FakeRuntime]:
    runtime = FakeRuntime(script)
    monkeypatch.setattr(llm_bedrock, "bedrock_sdk_client", lambda *a, **k: runtime)
    values = {
        "llm_family": "claude",
        "aws_bearer_token_bedrock": "test-token",
        "llm_max_retries": 1,
        **settings,
    }
    client = BedrockClient(Settings(_env_file=None, **values), sleep=lambda _: None)
    return client, runtime


def test_factory_uses_the_requested_task() -> None:
    settings = Settings(_env_file=None, llm_family="claude", llm_intake_tier="balanced")
    client = make_llm_client(settings, task="intake")
    assert isinstance(client, BedrockClient)
    assert client.models_in_order() == [SONNET, HAIKU]
    assert make_llm_client(settings).models_in_order() == [HAIKU, SONNET]


def test_plain_prompt_is_one_user_turn_and_output_is_capped(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, runtime = make(monkeypatch, {HAIKU: [answer({"text": "OK"})]})
    result = client.generate(
        "hi", purpose="smoke", config=GenerationConfig(max_output_tokens=99999, temperature=0.2)
    )
    sent = runtime.sent[0]
    assert sent["messages"] == [{"role": "user", "content": [{"text": "hi"}]}]
    # Claude 5.5 rejects temperature (measured 16 Dec), so it is left out for these models.
    assert sent["inferenceConfig"] == {"maxTokens": 2048}
    assert (result.text, result.finish_reason, result.model) == ("OK", "STOP", HAIKU)
    assert (result.usage.prompt_tokens, result.usage.output_tokens) == (100, 20)


def test_json_schema_and_thinking_level_map_to_output_config(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, runtime = make(
        monkeypatch, {HAIKU: [answer({"text": "{}"})]}, llm_thinking_level="minimal"
    )
    client.generate("x", purpose="t", config=GenerationConfig(json_schema={"type": "object"}))
    output = runtime.sent[0]["outputConfig"]
    assert output["effort"] == "low"
    assert output["textFormat"]["type"] == "json_schema"
    sent_schema = output["textFormat"]["structure"]["jsonSchema"]["schema"]
    assert sent_schema == '{"type": "object", "additionalProperties": false}'


@pytest.mark.parametrize(
    ("tier", "model", "choice"), [("budget", HAIKU, "any"), ("balanced", SONNET, "auto")]
)
def test_forced_tools_use_any_only_where_the_model_accepts_it(
    monkeypatch: pytest.MonkeyPatch, tier: str, model: str, choice: str
) -> None:
    call = {"toolUse": {"toolUseId": "t1", "name": "pick", "input": {"item": "desk"}}}
    client, runtime = make(monkeypatch, {model: [answer(call, stop="tool_use")]}, llm_tier=tier)
    config = GenerationConfig(system="Use tools.", tools=(TOOL,), force_tools=("pick",))
    result = client.generate([Message(role="user", text="go")], purpose="agent", config=config)
    sent = runtime.sent[0]
    assert sent["system"] == [{"text": "Use tools."}]
    assert sent["toolConfig"]["toolChoice"] == {choice: {}}
    assert sent["toolConfig"]["tools"][0]["toolSpec"]["inputSchema"] == {"json": TOOL.parameters}
    assert result.finish_reason == "STOP"
    assert result.assistant_message is not None
    assert [(c.id, c.name, c.args) for c in result.assistant_message.tool_calls] == [
        ("t1", "pick", {"item": "desk"})
    ]
    assert result.assistant_message.provider_raw["content"] == [call]


@pytest.mark.parametrize(("family", "model"), [("claude", HAIKU), ("gpt", LUNA)])
def test_history_resends_the_model_turn_unchanged_with_tool_results(
    monkeypatch: pytest.MonkeyPatch, family: str, model: str
) -> None:
    call = {"toolUse": {"toolUseId": "t1", "name": "pick", "input": {"item": "desk"}}}
    opaque = {"reasoningContent": {"redactedContent": b"\xff\x00\x80"}}
    first_reply = (
        answer(opaque, call, stop="tool_use") if family == "gpt" else answer(call, stop="tool_use")
    )
    client, runtime = make(
        monkeypatch, {model: [first_reply, answer({"text": "done"})]}, llm_family=family
    )
    config = GenerationConfig(tools=(TOOL,))
    first = client.generate([Message(role="user", text="go")], purpose="agent", config=config)
    assert first.assistant_message is not None
    history = [
        Message(role="user", text="go"),
        first.assistant_message,
        Message(role="user", tool_results=(ToolResult("pick", {"status": "ok"}, "t1"),)),
    ]
    client.generate(history, purpose="agent", config=config)
    messages = runtime.sent[1]["messages"]
    assert messages[1] is first.assistant_message.provider_raw
    if family == "gpt":
        assert messages[1]["content"][0]["reasoningContent"]["redactedContent"] == b"\xff\x00\x80"
    assert messages[2] == {
        "role": "user",
        "content": [{"toolResult": {"toolUseId": "t1", "content": [{"json": {"status": "ok"}}]}}],
    }


@pytest.mark.parametrize(
    ("stop", "finish"),
    [
        ("max_tokens", "MAX_TOKENS"),
        ("guardrail_intervened", "SAFETY"),
        ("content_filtered", "SAFETY"),
        ("something_new", "something_new"),
    ],
)
def test_stop_reasons_are_normalised(
    monkeypatch: pytest.MonkeyPatch, stop: str, finish: str
) -> None:
    client, _ = make(monkeypatch, {HAIKU: [answer({"text": "x"}, stop=stop)]})
    assert client.generate("x", purpose="t").finish_reason == finish


def test_throttling_is_retried_then_falls_back(monkeypatch: pytest.MonkeyPatch) -> None:
    busy = client_error("ThrottlingException", 429)
    client, runtime = make(
        monkeypatch, {HAIKU: [busy, busy], SONNET: [answer({"text": "fallback"})]}
    )
    result = client.generate("x", purpose="t")
    assert [s["modelId"] for s in runtime.sent] == [HAIKU, HAIKU, SONNET]
    assert result.used_fallback and result.text == "fallback"
    assert [a.error for a in result.failed_attempts] == ["HTTP 429 ThrottlingException"] * 2


@pytest.mark.parametrize(
    "slow",
    [client_error("ModelTimeoutException", 408), ReadTimeoutError(endpoint_url="https://x")],
)
def test_slow_failure_goes_straight_to_the_fallback(
    monkeypatch: pytest.MonkeyPatch, slow: Exception
) -> None:
    client, runtime = make(monkeypatch, {HAIKU: [slow], SONNET: [answer({"text": "ok"})]})
    assert client.generate("x", purpose="t").used_fallback
    assert [s["modelId"] for s in runtime.sent] == [HAIKU, SONNET]


def test_rejected_request_does_not_fall_back(monkeypatch: pytest.MonkeyPatch) -> None:
    client, runtime = make(monkeypatch, {HAIKU: [client_error("ValidationException")]})
    with pytest.raises(LLMRequestError):
        client.generate("x", purpose="t")
    assert len(runtime.sent) == 1


def test_connection_errors_on_every_model_are_an_unknown_outcome(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    down = EndpointConnectionError(endpoint_url="https://x")
    client, _ = make(monkeypatch, {HAIKU: [down, down], SONNET: [down, down]})
    with pytest.raises(LLMUnavailableError) as raised:
        client.generate("x", purpose="t")
    assert raised.value.requests_sent == 4


def test_answer_settles_the_ledger_at_the_tier_price(monkeypatch: pytest.MonkeyPatch) -> None:
    client, _ = make(
        monkeypatch,
        {HAIKU: [answer({"text": "ok"})]},
        llm_attempt_reserve_eur="0.01",
        api_usd_to_eur="1",
    )
    ledger = plan_cost_ledger(client.settings)
    client.generate("x", purpose="t", ledger=ledger)
    # 100 input x 0.11 + 20 output x 0.55 USD per million tokens, at 1 EUR per USD.
    assert ledger.accounted_eur == Decimal("0.000022")


def test_missing_credentials_are_a_local_config_error() -> None:
    client = BedrockClient(
        Settings(_env_file=None, llm_family="claude", aws_bearer_token_bedrock=None)
    )
    with pytest.raises(LLMConfigError):
        client.generate("x", purpose="t")


def test_api_key_is_sent_as_bearer_token_without_aws_signature() -> None:
    settings = Settings(_env_file=None, aws_bearer_token_bedrock="secret-token")
    sdk = llm_bedrock.bedrock_sdk_client(settings, "bedrock-runtime", 5)
    assert sdk.meta.config.retries["total_max_attempts"] == 1
    seen: dict[str, str] = {}

    def capture(request: AWSPreparedRequest, **_: object) -> AWSResponse:
        seen.update(request.headers)
        raw = type("Raw", (), {"stream": lambda self, **k: iter([b"{}"])})()
        return AWSResponse(request.url, 200, {}, raw)

    # Registered after the bearer hook, so it sees the final headers and stops the send.
    sdk.meta.events.register("before-send.bedrock-runtime.*", capture)
    sdk.converse(modelId=HAIKU, messages=[{"role": "user", "content": [{"text": "x"}]}])
    assert seen["Authorization"] == "Bearer secret-token"
    assert "X-Amz-Date" not in seen


def test_request_shape_matches_the_converse_api() -> None:
    """botocore validates every parameter against the Bedrock service model."""
    settings = Settings(_env_file=None, llm_thinking_level="low")
    config = GenerationConfig(
        system="s", tools=(TOOL,), force_tools=("pick",), temperature=0.1, max_output_tokens=50
    )
    sdk = boto3.client(
        "bedrock-runtime",
        region_name="eu-central-1",
        aws_access_key_id="x",
        aws_secret_access_key="y",
    )
    request = llm_bedrock.converse_request([Message(role="user", text="go")], config, settings)
    with Stubber(sdk) as stub:
        stub.add_response("converse", answer({"text": "ok"}), {**request, "modelId": ANY})
        sdk.converse(modelId=HAIKU, **request)
    json_request = llm_bedrock.converse_request(
        "go", GenerationConfig(json_schema={"type": "object"}), settings
    )
    with Stubber(sdk) as stub:
        stub.add_response("converse", answer({"text": "{}"}), {**json_request, "modelId": ANY})
        sdk.converse(modelId=HAIKU, **json_request)


def test_planning_route_builds_a_bedrock_client_when_selected() -> None:
    from fastapi import FastAPI, Request

    from roomcraft_api import planning_routes

    settings = Settings(
        _env_file=None,
        llm_family="claude",
        aws_bearer_token_bedrock="test-token",
        gemini_api_key="embedding-key",  # style search still embeds with Gemini
        llm_attempt_reserve_eur="0.03",
        api_usd_to_eur="0.92",
    )
    request = Request({"type": "http", "app": FastAPI()})
    client = planning_routes.get_plan_client(request, settings)
    assert isinstance(client, BedrockClient) and client.models.primary == HAIKU
    client.close()


def test_json_schema_is_sent_in_the_form_claude_accepts() -> None:
    """Measured 16 Dec: Bedrock rejects open objects and maxItems in structured output."""
    import json

    from roomcraft_api.intake.service import response_schema

    request = llm_bedrock.converse_request(
        "x", GenerationConfig(json_schema=response_schema()), Settings(_env_file=None)
    )
    sent = json.loads(request["outputConfig"]["textFormat"]["structure"]["jsonSchema"]["schema"])

    def nodes(node: object) -> list[dict]:
        if isinstance(node, list):
            return [n for item in node for n in nodes(item)]
        if not isinstance(node, dict):
            return []
        return [node, *[n for value in node.values() for n in nodes(value)]]

    objects = [n for n in nodes(sent) if n.get("type") == "object" or "properties" in n]
    assert objects and all(n["additionalProperties"] is False for n in objects)
    assert not any(llm_bedrock._UNSUPPORTED_SCHEMA_KEYS & n.keys() for n in nodes(sent))
    assert "maxItems" in json.dumps(response_schema())  # the caller's schema is unchanged


def test_gpt_intake_keeps_json_after_reasoning(monkeypatch: pytest.MonkeyPatch) -> None:
    from roomcraft_api.llm import ProviderJsonLLM

    reply = answer({"reasoningContent": {}}, {"text": '{"category":"desk"}'})
    client, runtime = make(monkeypatch, {LUNA: [reply]}, llm_family="gpt", llm_thinking_level="low")
    result = ProviderJsonLLM(client.settings, client).generate_json("desk", TOOL.parameters)
    assert result.text == '{"category":"desk"}'
    assert runtime.sent[0]["outputConfig"]["effort"] == "low"
    assert "temperature" not in runtime.sent[0]["inferenceConfig"]


def test_gpt_tool_fallback_stays_in_family(monkeypatch: pytest.MonkeyPatch) -> None:
    client, runtime = make(
        monkeypatch,
        {
            LUNA: [client_error("ModelTimeoutException", 408)],
            TERRA: [
                answer(
                    {"toolUse": {"toolUseId": "one", "name": "pick", "input": {"item": "desk"}}},
                    stop="tool_use",
                )
            ],
        },
        llm_family="gpt",
    )
    result = client.generate(
        "desk", purpose="agent", config=GenerationConfig(tools=(TOOL,), force_tools=("pick",))
    )
    assert result.model == TERRA and result.used_fallback
    assert [r["modelId"] for r in runtime.sent] == [LUNA, TERRA]
    assert all(r["toolConfig"]["toolChoice"] == {"any": {}} for r in runtime.sent)


def test_shortened_timeout_stops_without_fallback_or_cooldown(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client, runtime = make(monkeypatch, {HAIKU: [ReadTimeoutError(endpoint_url="https://x")]})
    client._clock = lambda: 0.0
    with pytest.raises(LLMDeadlineError):
        client.generate("hi", purpose="agent", deadline=12.5)
    assert len(runtime.sent) == 1
    assert not client.is_cooling_down(HAIKU)


def test_partial_tool_batch_cannot_run(monkeypatch: pytest.MonkeyPatch) -> None:
    from roomcraft_api.agent_loop import run_agent_round
    from roomcraft_api.agent_tools import ToolDispatcher, TurnState

    tool = {"toolUse": {"toolUseId": "one", "name": "propose_selection", "input": {}}}
    client, _ = make(
        monkeypatch, {HAIKU: [answer(tool, {"toolUse": {"name": "bad"}}, stop="max_tokens")]}
    )
    result = run_agent_round(
        client, ToolDispatcher(TurnState()), "system", settings=client.settings
    )
    assert result.stop_reason == "incomplete" and not result.rejections
    assert not result.complete


def test_attempt_cost_and_cap_follow_actual_model(monkeypatch: pytest.MonkeyPatch) -> None:
    from roomcraft_api.llm import ProviderJsonLLM, cost_eur
    from roomcraft_api.llm_client import LLMSpendLimitError

    client, runtime = make(
        monkeypatch,
        {SONNET: [client_error("ThrottlingException", 429)], HAIKU: [answer({"text": "{}"})]},
        llm_tier="balanced",
        llm_max_retries=0,
        api_usd_to_eur="0.5",
        llm_attempt_reserve_eur="0.01",
        session_spend_cap_eur=0.02,
        llm_price_input_eur_per_mtok=1,
        llm_price_output_eur_per_mtok=2,
    )
    ledger = plan_cost_ledger(client.settings)
    result = ProviderJsonLLM(client.settings, client).generate_json(
        "wish", {"type": "object"}, ledger=ledger
    )
    assert result.model == HAIKU and result.requests == 2
    assert cost_eur(result, client.settings) == 0.000011
    assert ledger.accounted_eur == Decimal("0.010011")
    assert [entry.basis for entry in ledger.entries] == [
        "conservative_reservation",
        "reported_usage",
    ]
    with pytest.raises(LLMSpendLimitError):
        client.generate("again", purpose="wish_intake", ledger=ledger)
    assert [r["modelId"] for r in runtime.sent] == [SONNET, HAIKU]


def test_discovery_separates_embeddings_and_task_models(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from roomcraft_api import check_llm
    from roomcraft_api.llm_gemini import GeminiClient

    settings = Settings(_env_file=None, llm_family="claude", llm_intake_tier="balanced")
    monkeypatch.setattr(check_llm, "get_settings", lambda: settings)
    monkeypatch.setattr(BedrockClient, "available_models", lambda self: {HAIKU})
    monkeypatch.setattr(GeminiClient, "available_models", lambda self: {settings.embedding_model})
    assert check_llm.main() == 1
    assert capsys.readouterr().out.splitlines() == [
        f"{HAIKU}: available",
        f"{SONNET}: NOT available",
        f"{settings.embedding_model}: available",
    ]


@pytest.mark.slow
@pytest.mark.parametrize("stale", [False, True])
def test_bedrock_proposal_requires_current_verification(
    monkeypatch: pytest.MonkeyPatch, stale: bool
) -> None:
    from test_orchestrator import SETTINGS, proposal, setup

    from roomcraft_api import orchestrator

    dispatcher, inputs, products = setup()
    replies = [
        answer(
            *[
                {"toolUse": {"name": call.name, "toolUseId": f"tool-{i}", "input": call.args}}
                for i, call in enumerate(turn)
            ],
            stop="tool_use",
        )
        for turn in proposal(products)
    ]
    client, _ = make(monkeypatch, {HAIKU: replies})
    if stale:
        monkeypatch.setattr(orchestrator, "report_is_current", lambda *args: False)
    outcome = orchestrator.plan_room(client, dispatcher, inputs, settings=SETTINGS)
    if stale:
        assert outcome.status == "release_check_failed" and outcome.plan is None
    else:
        assert outcome.released and outcome.report and outcome.report.passed
        assert outcome.plan and outcome.plan.total_cents() == 30494


@pytest.mark.parametrize("usage", [{"inputTokens": 100}, {"inputTokens": 1, "outputTokens": -1}])
def test_bad_token_counts_keep_reservation(
    monkeypatch: pytest.MonkeyPatch, usage: dict[str, int]
) -> None:
    response = answer({"text": "ok"})
    response["usage"] = usage
    client, _ = make(
        monkeypatch, {HAIKU: [response]}, api_usd_to_eur="1", llm_attempt_reserve_eur="0.03"
    )
    ledger = plan_cost_ledger(client.settings)
    client.generate("hi", purpose="agent", ledger=ledger)
    assert ledger.accounted_eur == Decimal("0.03")


def test_rejected_tool_is_never_executed(monkeypatch: pytest.MonkeyPatch) -> None:
    from roomcraft_api.agent_loop import run_agent_round
    from roomcraft_api.agent_tools import ToolDispatcher, TurnState

    tool = {
        "toolUse": {"toolUseId": "one", "name": "raise_budget", "input": {"budget_cents": 999999}}
    }
    client, _ = make(monkeypatch, {HAIKU: [answer(tool, stop="tool_use")]}, agent_max_steps=1)
    result = run_agent_round(client, ToolDispatcher(TurnState()), "test", settings=client.settings)
    assert not result.complete and result.rejections == ["tool_not_authorized"]
