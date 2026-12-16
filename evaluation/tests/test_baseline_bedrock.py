"""Bedrock LLM-only baseline provider with a fake runtime client. No live API calls."""

from __future__ import annotations

import json
import sys
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from botocore.exceptions import ClientError

from evaluation import baseline
from evaluation.baseline_provider import GenerationFailure
from evaluation.baseline_provider_bedrock import BedrockBaseline, BedrockBaselineSettings
from roomcraft_api.config import Settings

HAIKU = "eu.anthropic.claude-haiku-5-5"


def reply(text: str, stop: str = "end_turn", usage: dict | None = None) -> dict[str, Any]:
    return {
        "output": {"message": {"role": "assistant", "content": [{"text": text}]}},
        "stopReason": stop,
        "usage": usage or {"inputTokens": 1000, "outputTokens": 100, "totalTokens": 1100},
    }


class FakeRuntime:
    def __init__(self, *outcomes: object) -> None:
        self.outcomes = list(outcomes)
        self.sent: list[dict[str, Any]] = []

    def converse(self, **params: object) -> object:
        self.sent.append(params)
        outcome = self.outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    def close(self) -> None:
        pass


def provider(*outcomes: object, **config: object) -> tuple[BedrockBaseline, FakeRuntime]:
    runtime = FakeRuntime(*outcomes)
    settings = BedrockBaselineSettings(_env_file=None, **config)
    return BedrockBaseline(Settings(_env_file=None), settings, client=runtime), runtime


def test_complete_reply_is_recorded_in_the_grader_shape_and_charged_at_tier_price() -> None:
    p, runtime = provider(reply('{"status": "no_plan"}'))
    call = p.generate("prompt")
    assert (call.outcome, call.finish_reason, call.raw_text) == (
        "ok",
        "STOP",
        '{"status": "no_plan"}',
    )
    assert call.raw_candidates == [
        {
            "stop_reason": "end_turn",
            "finish_reason": "STOP",
            "parts": [{"text": '{"status": "no_plan"}'}],
        }
    ]
    # 1000 x 0.11 + 100 x 0.55 USD per million tokens.
    assert call.cost_basis == "reported_tokens" and call.accounted_usd == Decimal("0.000165")
    assert runtime.sent[0]["modelId"] == HAIKU
    assert runtime.sent[0]["outputConfig"] == {"effort": "low"}
    assert "toolConfig" not in runtime.sent[0]


def test_cut_off_reply_is_truncated_and_not_graded() -> None:
    p, _ = provider(reply("{", stop="max_tokens"))
    call = p.generate("prompt")
    assert call.outcome == "truncated" and baseline.grade_call(None, call) is None  # type: ignore[arg-type]


def test_provider_error_is_sanitized_and_stops_the_run() -> None:
    error = ClientError(
        {
            "Error": {"Code": "ThrottlingException", "Message": "secret detail"},
            "ResponseMetadata": {"HTTPStatusCode": 429},
        },
        "Converse",
    )
    p, runtime = provider(error)
    call = p.generate("prompt")
    assert (call.outcome, call.error_code, call.http_status) == (
        "provider_error",
        "RATE_LIMIT",
        429,
    )
    assert "secret" not in call.model_dump_json()
    assert call.cost_basis == "conservative_reservation"  # Bedrock may still bill
    assert p.generate("prompt").error_code == "RATE_LIMIT" and len(runtime.sent) == 1


def test_unconfirmed_usage_keeps_the_reservation_and_stops() -> None:
    p, _ = provider(reply("{}", usage={"inputTokens": 10}))
    call = p.generate("prompt")
    assert call.error_code == "USAGE_UNCONFIRMED"
    assert call.cost_basis == "conservative_reservation"


def test_spend_cap_and_request_limit_block_before_sending() -> None:
    p, runtime = provider(reply("{}"), spend_cap_usd="0.0001")
    assert p.generate("prompt").error_code == "SPEND_LIMIT" and not runtime.sent
    p, runtime = provider(reply("{}"), reply("{}"), max_requests=1)
    p.generate("prompt")
    assert p.generate("prompt").error_code == "REQUEST_LIMIT" and len(runtime.sent) == 1


def test_non_bedrock_or_unpriced_model_is_refused() -> None:
    with pytest.raises(GenerationFailure, match="UNSUPPORTED_GENERATION_MODEL"):
        provider(model="gemini-3.8-flash")


def test_run_dev_with_bedrock_records_provider_in_manifest(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    runtime = FakeRuntime(reply("not JSON"))
    monkeypatch.setattr(
        baseline,
        "BedrockBaseline",
        lambda application, config: BedrockBaseline(application, config, client=runtime),
    )
    monkeypatch.setattr(baseline, "get_settings", lambda: Settings(_env_file=None))
    output = tmp_path / "baseline-dev"
    argv = ["baseline", "run-dev", "--max-cases", "1", "--provider", "bedrock"]
    monkeypatch.setattr(sys, "argv", [*argv, "--output", str(output)])
    baseline.main()
    manifest = json.loads((output / "manifest.json").read_bytes())
    assert manifest["provider"] == "bedrock" and manifest["model"] == HAIKU
    assert manifest["settings"]["region"] == "eu-central-1"
    assert len(runtime.sent) == 1
