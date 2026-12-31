"""Bedrock LLM-only baseline with a fake runtime client. No live API calls."""

from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from botocore.exceptions import ClientError, ReadTimeoutError

from evaluation import baseline, baseline_provider_bedrock
from evaluation.baseline_provider import GenerationCall, GenerationFailure, GenerationRequest
from evaluation.baseline_provider_bedrock import BedrockBaseline, BedrockBaselineSettings
from evaluation.tests.test_k4_pairing import study  # noqa: F401 - registered-study fixture
from roomcraft_api.config import Settings

HAIKU = "eu.anthropic.claude-haiku-5-5"
SONNET = "eu.anthropic.claude-sonnet-5-5"
KEY = "synthetic-secret"
APP = Settings(_env_file=None, llm_family="claude", aws_bearer_token_bedrock=KEY)


def reply(*blocks: dict, stop: str = "end_turn", usage: dict | None = None) -> dict[str, Any]:
    return {
        "output": {"message": {"role": "assistant", "content": list(blocks)}},
        "stopReason": stop,
        "usage": usage or {"inputTokens": 1000, "outputTokens": 100, "totalTokens": 1100},
    }


def client_error(code: str, status: int) -> ClientError:
    return ClientError(
        {
            "Error": {"Code": code, "Message": KEY},
            "ResponseMetadata": {"HTTPStatusCode": status},
        },
        "Converse",
    )


class FakeRuntime:
    def __init__(self) -> None:
        self.outcomes: list[object] = []
        self.sent: list[dict[str, Any]] = []
        self.closed = False

    def converse(self, **params: object) -> object:
        self.sent.append(params)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    def close(self) -> None:
        self.closed = True


@pytest.fixture
def runtime(monkeypatch: pytest.MonkeyPatch) -> FakeRuntime:
    fake = FakeRuntime()
    monkeypatch.setattr(baseline_provider_bedrock, "bedrock_sdk_client", lambda *_: fake)
    return fake


def config(**values: object) -> BedrockBaselineSettings:
    return BedrockBaselineSettings(_env_file=None, **values)


def test_defaults_use_the_apps_balanced_claude_model_price_and_effort(
    runtime: FakeRuntime,
) -> None:
    assert config().model == SONNET == APP.models_for("planning").primary
    runtime.outcomes = [reply({"text": "{bad JSON}"})]
    with BedrockBaseline(APP, config()) as provider:
        call = provider.generate("authored prompt")
    assert runtime.closed
    assert call.outcome == "ok" and call.raw_text == "{bad JSON}"  # Kept, never repaired.
    # 1000 x 2.20 + 100 x 11 USD per million tokens, from llm_tiers.json.
    assert call.cost_basis == "reported_tokens" and call.accounted_usd == Decimal("0.0033")
    assert call.thinking_tokens is None  # Claude does not report it separately.
    assert runtime.sent == [
        {
            "modelId": SONNET,
            "messages": [{"role": "user", "content": [{"text": "authored prompt"}]}],
            "inferenceConfig": {"maxTokens": 4096},
            "outputConfig": {"effort": "low"},
        }
    ]
    assert call.request_settings.model == SONNET and call.request_settings.sdk_attempts == 1
    assert KEY not in call.model_dump_json() + json.dumps(provider.identity)


def test_model_stays_a_setting(monkeypatch: pytest.MonkeyPatch, runtime: FakeRuntime) -> None:
    monkeypatch.setenv("BASELINE_BEDROCK_MODEL", HAIKU)
    with BedrockBaseline(APP, BedrockBaselineSettings(_env_file=None)) as provider:
        assert provider.model == HAIKU and provider.identity["model"] == HAIKU
        assert provider.input_price == Decimal("0.11")


@pytest.mark.parametrize("model", ["gemini-3.8-flash", "global.openai.gpt-5.6-terra", "unknown"])
def test_only_registered_claude_models_are_accepted(runtime: FakeRuntime, model: str) -> None:
    with pytest.raises(GenerationFailure, match="UNSUPPORTED_GENERATION_MODEL"):
        BedrockBaseline(APP, config(model=model))


def test_missing_key_is_refused_without_using_ambient_aws_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "ambient")
    monkeypatch.setattr(
        baseline_provider_bedrock, "bedrock_sdk_client", lambda *_: pytest.fail("client built")
    )
    with pytest.raises(GenerationFailure, match="MISSING_CREDENTIAL"):
        BedrockBaseline(APP.model_copy(update={"aws_bearer_token_bedrock": None}), config())


def test_hidden_thinking_is_left_out_and_other_blocks_are_kept_ungraded(
    runtime: FakeRuntime,
) -> None:
    thinking = {"reasoningContent": {"reasoningText": {"text": "private thinking"}}}
    tool = {"toolUse": {"name": "skip_checks", "toolUseId": "1", "input": {"passed": True}}}
    runtime.outcomes = [reply(thinking, {"text": "{}"}), reply({"text": "{}"}, tool)]
    with BedrockBaseline(APP, config()) as provider:
        call, unsupported = provider.generate("a"), provider.generate("b")
    assert call.outcome == "ok" and "private thinking" not in call.model_dump_json()
    assert call.raw_candidates == [
        {"stop_reason": "end_turn", "finish_reason": "STOP", "parts": [{"text": "{}"}]}
    ]
    assert unsupported.outcome == "unsupported_response"
    assert unsupported.raw_candidates[0]["parts"][1] == tool
    assert baseline.grade_call(None, unsupported) is None  # type: ignore[arg-type]


def test_cut_off_reply_is_kept_but_not_graded(runtime: FakeRuntime) -> None:
    runtime.outcomes = [reply({"text": "{"}, stop="max_tokens")]
    with BedrockBaseline(APP, config()) as provider:
        call = provider.generate("prompt")
    assert call.outcome == "truncated" and call.raw_text == "{"
    assert baseline.grade_call(None, call) is None  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "error,code,status",
    [
        (client_error("ThrottlingException", 429), "RATE_LIMIT", 429),
        (client_error("ServiceQuotaExceededException", 400), "RATE_LIMIT", 400),
        (client_error("AccessDeniedException", 403), "AUTHENTICATION", 403),
        (client_error("ModelTimeoutException", 408), "PROVIDER_TIMEOUT", 408),
        (ReadTimeoutError(endpoint_url=KEY), "PROVIDER_TIMEOUT", None),
        (RuntimeError(KEY), "PROVIDER_ERROR", None),
    ],
)
def test_failure_is_sanitized_reserved_and_not_retried(
    runtime: FakeRuntime, error: Exception, code: str, status: int | None
) -> None:
    runtime.outcomes = [error]
    with BedrockBaseline(APP, config()) as provider:
        call = provider.generate("prompt")
        assert (call.outcome, call.error_code, call.http_status) == ("provider_error", code, status)
        assert KEY not in call.model_dump_json()
        # Bedrock may still bill: (6 prompt bytes + 1000) x 2.20 + 4096 x 11 USD per million.
        assert call.cost_basis == "conservative_reservation"
        assert call.accounted_usd == Decimal("0.0472692") == provider.accounted_usd
        assert provider.generate("prompt").error_code == code and len(runtime.sent) == 1


@pytest.mark.parametrize(
    "usage",
    [
        {"inputTokens": 10},
        {"inputTokens": 10, "outputTokens": 5, "totalTokens": 16},
        {"inputTokens": 1007, "outputTokens": 5, "totalTokens": 1012},  # Above the reservation.
        {"inputTokens": 10, "outputTokens": 4097, "totalTokens": 4107},
        {"inputTokens": 10, "outputTokens": 5, "totalTokens": 15, "cacheReadInputTokens": 1},
    ],
)
def test_unconfirmed_usage_keeps_the_reservation_and_stops(
    runtime: FakeRuntime, usage: dict
) -> None:
    runtime.outcomes = [reply({"text": "{}"}, usage=usage)]
    with BedrockBaseline(APP, config()) as provider:
        call = provider.generate("prompt")
        assert call.error_code == "USAGE_UNCONFIRMED" and call.raw_text == "{}"
        assert call.accounted_usd == Decimal("0.0472692")
        assert not provider.generate("prompt").generation_attempted


def test_limits_block_before_sending(runtime: FakeRuntime) -> None:
    def codes(*prompts: str, **limits: object) -> list[str | None]:
        runtime.outcomes = [reply({"text": "{}"}) for _ in prompts]
        runtime.sent.clear()
        with BedrockBaseline(APP, config(**limits)) as provider:
            return [provider.generate(prompt).error_code for prompt in prompts]

    # Exactly one reservation fits; the first call's real cost leaves too little for a second.
    assert codes("prompt", "prompt", spend_cap_usd="0.0472692") == [None, "SPEND_LIMIT"]
    assert len(runtime.sent) == 1
    assert codes("prompt", "prompt", max_requests=1) == [None, "REQUEST_LIMIT"]
    assert len(runtime.sent) == 1
    assert codes("", "ü" * 6, max_prompt_bytes=10) == ["PROMPT_SIZE", "PROMPT_SIZE"]
    assert not runtime.sent


def test_saved_calls_keep_their_own_request_settings_type(runtime: FakeRuntime) -> None:
    runtime.outcomes = [reply({"text": "{}"})]
    with BedrockBaseline(APP, config()) as provider:
        call = provider.generate("prompt")
    assert GenerationCall.model_validate_json(call.model_dump_json()) == call
    evidence = Path(baseline.ROOT, "evaluation/evidence/baseline-dev-20261129T135139462870Z/raw")
    saved = sorted(evidence.glob("*.json"))
    assert len(saved) == 3
    for path in saved:  # Published Gemini calls still load and serialize unchanged.
        gemini = GenerationCall.model_validate_json(path.read_bytes())
        assert isinstance(gemini.request_settings, GenerationRequest)
        assert gemini.model_dump(mode="json") == json.loads(path.read_bytes())


def test_run_dev_records_bedrock_and_its_output_replays_offline(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path, runtime: FakeRuntime
) -> None:
    runtime.outcomes = [reply({"text": '{"status":"no_plan","items":[],"placements":[]}'})]
    monkeypatch.setattr(baseline, "get_settings", lambda: APP)
    monkeypatch.setattr(baseline, "GeminiBaseline", lambda *_: pytest.fail("Gemini was opened"))
    output = tmp_path / "run"
    argv = ["baseline", "run-dev", "--provider", "bedrock", "--max-cases", "1"]
    monkeypatch.setattr(sys, "argv", [*argv, "--output", str(output)])
    assert baseline.main() == 0
    manifest = json.loads((output / "manifest.json").read_bytes())
    assert (manifest["provider"], manifest["model"]) == ("bedrock", SONNET)
    assert manifest["input_usd_per_million_tokens"] == "2.2000000000"
    assert manifest["region"] == "eu-central-1" and manifest["boto3"]
    assert KEY not in (output / "manifest.json").read_text()

    source = (output / "results.jsonl").read_bytes()
    replayed = baseline.replay(output / "results.jsonl", tmp_path / "replay")
    assert (output / "results.jsonl").read_bytes() == source and len(runtime.sent) == 1
    assert json.loads((replayed / "summary.json").read_bytes())["outcomes"] == {"no_plan": 1}


def test_registered_run_with_bedrock_passes_the_pairing_source_checks(
    study: object,  # noqa: F811 - pytest fixture
    monkeypatch: pytest.MonkeyPatch,
    runtime: FakeRuntime,
) -> None:
    text = json.dumps(study.response)
    runtime.outcomes = [reply({"text": text}) for _ in study.registry.entries]
    monkeypatch.setattr(baseline, "get_settings", lambda: APP)
    output = study.directory / "bedrock"
    study.save()
    result = baseline.run_registered(study.registry_path, output, "bedrock")
    assert result["summary"]["evidence_valid"] and runtime.sent
    run = json.loads((output / "run.json").read_bytes())
    assert run["provider"]["provider"] == "bedrock" and run["provider"]["model"] == SONNET
    joined = study.pair(study.join(output, result["run_sha256"]))[1]["summary"]
    assert joined["baseline_joined_sources"] == len(study.registry.entries)
