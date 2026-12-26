"""Bedrock Converse client: request shape, parsing and the shared fallback rules. No network."""

from decimal import Decimal
from typing import Any

import boto3
import pytest
from botocore.awsrequest import AWSPreparedRequest, AWSResponse
from botocore.exceptions import (
    ClientError,
    EndpointConnectionError,
    HTTPClientError,
    ProxyConnectionError,
    ReadTimeoutError,
    SSLError,
)
from botocore.stub import ANY, Stubber

from roomcraft_api import llm_bedrock
from roomcraft_api.config import Settings
from roomcraft_api.llm_bedrock import BedrockClient
from roomcraft_api.llm_client import (
    LLMConfigError,
    LLMDeadlineError,
    LLMRequestError,
    LLMSpendLimitError,
    LLMUnavailableError,
    plan_cost_ledger,
)
from roomcraft_api.llm_factory import make_llm_client
from roomcraft_api.llm_messages import GenerationConfig, Message, ToolResult, ToolSpec

HAIKU = "eu.anthropic.claude-haiku-5-5"
LUNA = "global.openai.gpt-5.6-luna"
TERRA = "global.openai.gpt-5.6-terra"
SOL = "global.openai.gpt-5.6-sol"
SONNET = "eu.anthropic.claude-sonnet-5-5"
OPUS = "eu.anthropic.claude-opus-5-5"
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
        "llm_tier": "budget",
        "aws_bearer_token_bedrock": "test-token",
        "llm_max_retries": 1,
        **settings,
    }
    client = BedrockClient(Settings(_env_file=None, **values), sleep=lambda _: None)
    return client, runtime


def test_factory_uses_the_requested_task() -> None:
    settings = Settings(_env_file=None, llm_family="claude", llm_intake_tier="budget")
    client = make_llm_client(settings, task="intake")
    assert isinstance(client, BedrockClient)
    assert client.models_in_order() == [HAIKU, SONNET]
    assert make_llm_client(settings).models_in_order() == [SONNET, HAIKU]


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
    ("family", "tier", "model", "choice"),
    [
        ("claude", "budget", HAIKU, "any"),
        ("claude", "balanced", SONNET, "auto"),
        ("claude", "quality", OPUS, "auto"),
        ("gpt", "budget", LUNA, "any"),
        ("gpt", "balanced", TERRA, "any"),
        ("gpt", "quality", SOL, "any"),
    ],
)
def test_forced_tools_use_any_only_where_the_model_accepts_it(
    monkeypatch: pytest.MonkeyPatch, family: str, tier: str, model: str, choice: str
) -> None:
    call = {"toolUse": {"toolUseId": "t1", "name": "pick", "input": {"item": "desk"}}}
    client, runtime = make(
        monkeypatch, {model: [answer(call, stop="tool_use")]}, llm_family=family, llm_tier=tier
    )
    config = GenerationConfig(
        system="Use tools.", tools=(TOOL,), force_tools=("pick",), temperature=0.2
    )
    result = client.generate([Message(role="user", text="go")], purpose="agent", config=config)
    sent = runtime.sent[0]
    assert sent["outputConfig"]["effort"] == "low"
    assert "temperature" not in sent["inferenceConfig"]
    assert sent["system"] == [{"text": "Use tools."}]
    assert sent["toolConfig"]["toolChoice"] == {choice: {}}
    assert sent["toolConfig"]["tools"][0]["toolSpec"]["inputSchema"] == {"json": TOOL.parameters}
    assert result.finish_reason == "STOP"
    assert result.assistant_message is not None
    assert [(c.id, c.name, c.args) for c in result.assistant_message.tool_calls] == [
        ("t1", "pick", {"item": "desk"})
    ]
    assert result.assistant_message.provider_raw["content"] == [call]


@pytest.mark.parametrize(
    ("family", "tier", "model", "fallback"),
    [
        ("claude", "budget", HAIKU, None),
        ("gpt", "budget", LUNA, None),
        ("claude", "budget", HAIKU, SONNET),
        ("claude", "balanced", SONNET, HAIKU),
        ("claude", "quality", OPUS, SONNET),
        ("gpt", "budget", LUNA, TERRA),
        ("gpt", "balanced", TERRA, LUNA),
        ("gpt", "quality", SOL, TERRA),
    ],
)
def test_history_resends_the_model_turn_unchanged_with_tool_results(
    monkeypatch: pytest.MonkeyPatch, family: str, tier: str, model: str, fallback: str | None
) -> None:
    call = {"toolUse": {"toolUseId": "t1", "name": "pick", "input": {"item": "desk"}}}
    reasoning = (
        {"redactedContent": b"\xff\x00\x80"}
        if family == "gpt"
        else {"reasoningText": {"text": "test", "signature": "signed"}}
    )
    first_reply = answer({"reasoningContent": reasoning}, call, stop="tool_use")
    done = answer({"text": "done"})
    if fallback:
        timeout = client_error("ModelTimeoutException", 408)
        script = {model: [first_reply, timeout], fallback: [done]}
    else:
        script = {model: [first_reply, done]}
    client, runtime = make(monkeypatch, script, llm_family=family, llm_tier=tier)
    config = GenerationConfig(tools=(TOOL,), force_tools=("pick",))
    first = client.generate([Message(role="user", text="go")], purpose="agent", config=config)
    assert first.assistant_message is not None
    history = [
        Message(role="user", text="go"),
        first.assistant_message,
        Message(role="user", tool_results=(ToolResult("pick", {"status": "ok"}, "t1"),)),
    ]
    result = client.generate(history, purpose="agent", config=config)
    assert result.model == (fallback or model)
    if fallback:
        assert [request["modelId"] for request in runtime.sent] == [model, model, fallback]
        assert runtime.sent[1]["messages"] == runtime.sent[2]["messages"]
        expected_choice = "auto" if fallback == SONNET else "any"
        assert runtime.sent[2]["toolConfig"]["toolChoice"] == {expected_choice: {}}
    messages = runtime.sent[-1]["messages"]
    assert messages[1] is first.assistant_message.provider_raw
    assert messages[1]["content"] == [{"reasoningContent": reasoning}, call]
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
        ("something_new", "INCOMPLETE"),
    ],
)
def test_stop_reasons_are_normalised(
    monkeypatch: pytest.MonkeyPatch, stop: str, finish: str
) -> None:
    client, _ = make(monkeypatch, {HAIKU: [answer({"text": "x"}, stop=stop)]})
    assert client.generate("x", purpose="t").finish_reason == finish


@pytest.mark.parametrize(
    ("code", "status"),
    [("ThrottlingException", 429), ("429", 429), ("500", 500), ("502", 502), ("503", 503)],
)
def test_busy_is_retried_then_falls_back(
    monkeypatch: pytest.MonkeyPatch, code: str, status: int
) -> None:
    busy = client_error(code, status)
    client, runtime = make(
        monkeypatch, {HAIKU: [busy, busy], SONNET: [answer({"text": "fallback"})]}
    )
    result = client.generate("x", purpose="t")
    assert [s["modelId"] for s in runtime.sent] == [HAIKU, HAIKU, SONNET]
    assert result.used_fallback and result.text == "fallback"
    assert [a.error for a in result.failed_attempts] == [f"HTTP {status} {code}"] * 2


@pytest.mark.parametrize(
    "slow",
    [
        client_error("ModelTimeoutException", 408),
        ReadTimeoutError(endpoint_url="https://x"),
        client_error("408", 408),
        client_error("504", 504),
    ],
)
def test_slow_failure_goes_straight_to_the_fallback(
    monkeypatch: pytest.MonkeyPatch, slow: Exception
) -> None:
    client, runtime = make(monkeypatch, {HAIKU: [slow], SONNET: [answer({"text": "ok"})]})
    assert client.generate("x", purpose="t").used_fallback
    assert [s["modelId"] for s in runtime.sent] == [HAIKU, SONNET]


@pytest.mark.parametrize(
    "error", [client_error("ValidationException"), client_error("AccessDeniedException", 403)]
)
def test_rejected_request_does_not_fall_back(
    monkeypatch: pytest.MonkeyPatch, error: Exception
) -> None:
    client, runtime = make(monkeypatch, {HAIKU: [error]})
    with pytest.raises(LLMRequestError):
        client.generate("x", purpose="t")
    assert len(runtime.sent) == 1


@pytest.mark.parametrize(
    ("original", "expected"), [(403, "rejected"), (429, "busy"), (503, "busy"), (504, "slow")]
)
def test_bedrock_model_error_uses_original_status(original: int, expected: str) -> None:
    error = client_error("ModelErrorException", 424)
    error.response["originalStatusCode"] = original
    client = BedrockClient(Settings(_env_file=None, llm_family="claude"))
    assert client._classify_error(error)[0] == expected


@pytest.mark.parametrize(
    "down",
    [
        EndpointConnectionError(endpoint_url="https://x"),
        HTTPClientError(error="connection interrupted"),
        ProxyConnectionError(proxy_url="https://proxy.invalid"),
        SSLError(endpoint_url="https://x", error="connection interrupted"),
        client_error("ModelErrorException", 424),
    ],
)
def test_connection_errors_on_every_model_are_an_unknown_outcome(
    monkeypatch: pytest.MonkeyPatch, down: Exception
) -> None:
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


@pytest.mark.parametrize("region", [None, "eu-west-1"])
def test_bedrock_region_is_independent_of_host(
    monkeypatch: pytest.MonkeyPatch, region: str | None
) -> None:
    monkeypatch.setenv("AWS_REGION", "us-east-1")
    monkeypatch.delenv("BEDROCK_REGION", raising=False)
    if region:
        monkeypatch.setenv("BEDROCK_REGION", region)
    settings = Settings(_env_file=None, aws_bearer_token_bedrock="test-token")
    sdk = llm_bedrock.bedrock_sdk_client(settings, "bedrock-runtime", 5)
    try:
        assert sdk.meta.region_name == (region or "eu-central-1")
    finally:
        sdk.close()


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
    assert isinstance(client, BedrockClient) and client.models.primary == SONNET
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

    client, runtime = make(
        monkeypatch,
        {SONNET: [client_error("ThrottlingException", 429)], HAIKU: [answer({"text": "{}"})]},
        llm_tier="balanced",
        llm_max_retries=0,
        llm_max_input_bytes=4096,
        llm_max_output_tokens=512,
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

    settings = Settings(_env_file=None, llm_family="claude", llm_planning_tier="budget")
    monkeypatch.setattr(check_llm, "get_settings", lambda: settings)
    monkeypatch.setattr(BedrockClient, "available_models", lambda self: {HAIKU})
    monkeypatch.setattr(GeminiClient, "available_models", lambda self: {settings.embedding_model})
    assert check_llm.main() == 1
    assert capsys.readouterr().out.splitlines() == [
        f"{HAIKU}: available",
        f"{SONNET}: NOT available",
        f"{settings.embedding_model}: available",
    ]


def test_missing_embedding_key_does_not_hide_bedrock_discovery(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from roomcraft_api import check_llm

    settings = Settings(_env_file=None, llm_family="gpt", gemini_api_key=None)
    monkeypatch.setattr(check_llm, "get_settings", lambda: settings)
    monkeypatch.setattr(BedrockClient, "available_models", lambda self: {LUNA, TERRA})
    assert check_llm.main() == 1
    assert capsys.readouterr().out.splitlines() == [
        f"{LUNA}: available",
        f"{TERRA}: available",
        f"{settings.embedding_model}: GEMINI_API_KEY is not set (see .env.example).",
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


@pytest.mark.parametrize(
    ("family", "first", "backup"), [("gpt", LUNA, TERRA), ("claude", HAIKU, SONNET)]
)
def test_pricier_fallback_requires_its_own_reservation(
    monkeypatch: pytest.MonkeyPatch, family: str, first: str, backup: str
) -> None:
    # The first attempt retains 0.04. A second 0.04 would fit but the fallback
    # can cost more at the configured input and output limits.
    client, runtime = make(
        monkeypatch,
        {
            first: [client_error("ModelTimeoutException", 408)],
            backup: [answer({"text": "unexpected"})],
        },
        llm_family=family,
        llm_attempt_reserve_eur="0.04",
        session_spend_cap_eur=0.08,
        api_usd_to_eur="0.97",
    )
    ledger = plan_cost_ledger(client.settings)
    with pytest.raises(LLMSpendLimitError) as error:
        client.generate("desk", purpose="agent", ledger=ledger)
    assert error.value.requests_sent == 1 and ledger.accounted_eur == Decimal("0.04")
    assert [r["modelId"] for r in runtime.sent] == [first]


@pytest.mark.parametrize(
    ("family", "primary", "backup", "failures"),
    [("gpt", SOL, TERRA, 1), ("claude", OPUS, SONNET, 2)],
)
def test_unaffordable_retry_switches_before_backoff(
    monkeypatch: pytest.MonkeyPatch, family: str, primary: str, backup: str, failures: int
) -> None:
    busy = client_error("ThrottlingException", 429)
    client, runtime = make(
        monkeypatch,
        {primary: [busy] * failures, backup: [answer({"text": "ok"})]},
        llm_family=family,
        llm_tier="quality",
        api_usd_to_eur="0.92",
        llm_attempt_reserve_eur="0.04",
        llm_max_retries=2,
    )
    delays = []
    client._sleep = delays.append
    ledger = plan_cost_ledger(client.settings)
    result = client.generate("desk", purpose="agent", ledger=ledger)
    assert [r["modelId"] for r in runtime.sent] == [primary] * failures + [backup]
    assert result.used_fallback and len(result.failed_attempts) == failures
    assert len(delays) == failures - 1
    assert [e.basis for e in ledger.entries] == ["conservative_reservation"] * failures + [
        "reported_usage"
    ]
    assert ledger.accounted_eur <= ledger.cap_eur


@pytest.mark.parametrize("fits", [SOL, TERRA, None])
def test_budget_switch_at_exact_boundary_does_not_cool_down_a_healthy_model(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, fits: str | None
) -> None:
    client, runtime = make(
        monkeypatch,
        {SOL: [answer({"text": "ok"})], TERRA: [answer({"text": "ok"})]},
        llm_family="gpt",
        llm_tier="quality",
        api_usd_to_eur="0.92",
        llm_attempt_reserve_eur="0.04",
    )
    ledger = plan_cost_ledger(client.settings)
    available = client._attempt_bound(fits or TERRA)
    if fits is None:
        available -= Decimal("0.000001")
    prior = ledger.cap_eur - available
    ledger.settle(ledger.reserve("generation", prior), prior)
    caplog.set_level("INFO", logger="roomcraft_api.llm_client")
    if fits is None:
        with pytest.raises(LLMSpendLimitError) as error:
            client.generate("desk", purpose="agent", ledger=ledger)
        assert error.value.requests_sent == 0 and not runtime.sent
        assert ledger.accounted_eur == prior
    else:
        result = client.generate("desk", purpose="agent", ledger=ledger)
        assert [r["modelId"] for r in runtime.sent] == [fits]
        assert result.used_fallback == (fits == TERRA) and not result.failed_attempts
    assert ("reason=insufficient_reserve" in caplog.text) == (fits == TERRA)
    assert client.models_in_order() == [SOL, TERRA]


@pytest.mark.parametrize(("rate", "fallback"), [("0.97", TERRA), ("0.92", "")])
def test_sol_retry_cannot_exceed_cap_or_use_disabled_fallback(
    monkeypatch: pytest.MonkeyPatch, rate: str, fallback: str
) -> None:
    client, runtime = make(
        monkeypatch,
        {SOL: [client_error("ThrottlingException", 429)]},
        llm_family="gpt",
        llm_tier="quality",
        llm_fallback_model=fallback,
        api_usd_to_eur=rate,
        llm_attempt_reserve_eur="0.04",
    )
    ledger = plan_cost_ledger(client.settings)
    client._sleep = lambda _: pytest.fail("An unaffordable retry must not sleep")
    with pytest.raises(LLMSpendLimitError) as error:
        client.generate("desk", purpose="agent", ledger=ledger)
    assert error.value.requests_sent == 1
    assert [r["modelId"] for r in runtime.sent] == [SOL]
    assert ledger.accounted_eur == client._attempt_bound(SOL)


def test_gpt_history_default_and_explicit_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    history = "x" * 36767
    client, runtime = make(monkeypatch, {LUNA: [answer({"text": "ok"})]}, llm_family="gpt")
    client.generate(history, purpose="agent")
    assert len(runtime.sent) == 1
    assert client.settings.llm_max_input_bytes == 49152
    for family in ("gemini", "claude"):
        assert Settings(_env_file=None, llm_family=family).llm_max_input_bytes == 32768
    limited, runtime = make(monkeypatch, {}, llm_family="gpt", llm_max_input_bytes=32768)
    with pytest.raises(LLMRequestError, match="LLM_MAX_INPUT_BYTES"):
        limited.generate(history, purpose="agent")
    assert not runtime.sent


def test_gpt_cache_charges_match_intake_and_ledger(monkeypatch: pytest.MonkeyPatch) -> None:
    from roomcraft_api.llm import ProviderJsonLLM, cost_eur

    response = answer({"text": "{}"})
    response["usage"].update(cacheWriteInputTokens=200, cacheReadInputTokens=300, totalTokens=620)
    client, _ = make(
        monkeypatch,
        {TERRA: [response]},
        llm_family="gpt",
        llm_tier="balanced",
        api_usd_to_eur="0.5",
        llm_attempt_reserve_eur="0.01",
    )
    ledger = plan_cost_ledger(client.settings)
    result = ProviderJsonLLM(client.settings, client).generate_json(
        "wish", {"type": "object"}, ledger=ledger
    )
    # (100 * 2 + 200 * 2.50 + 300 * 0.20 + 20 * 12) * 0.5 / 1M
    assert ledger.accounted_eur == Decimal("0.0005")
    assert cost_eur(result, client.settings) == 0.0005
    assert result.prompt_tokens == 600
    assert client._attempt_bound(TERRA) == Decimal("0.073728")


def test_converse_respects_forced_tool_subset() -> None:
    other = ToolSpec("other", "Another tool", TOOL.parameters)
    config = GenerationConfig(tools=(TOOL, other), force_tools=("pick",))
    request = llm_bedrock.converse_request("go", config, Settings(_env_file=None))
    assert [tool["toolSpec"]["name"] for tool in request["toolConfig"]["tools"]] == ["pick"]


def test_schema_conversion_preserves_property_names_that_are_keywords() -> None:
    schema = {"type": "object", "properties": {"maximum": {"type": "number", "minimum": 0}}}
    assert llm_bedrock.closed_schema(schema) == {
        "type": "object",
        "properties": {"maximum": {"type": "number"}},
        "additionalProperties": False,
    }


@pytest.mark.parametrize("reason", [[], {}, "STOP"])
def test_invalid_stop_reason_cannot_release_an_answer(
    monkeypatch: pytest.MonkeyPatch, reason: object
) -> None:
    response = answer({"text": "ok"})
    response["stopReason"] = reason
    client, _ = make(monkeypatch, {HAIKU: [response]})
    result = client.generate("test", purpose="agent")
    assert result.finish_reason == "INCOMPLETE" and result.assistant_message is None
