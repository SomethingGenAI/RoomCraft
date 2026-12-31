"""Bounded paid Claude calls on Bedrock for the offline baseline; no tools, retry or repair.

Same interface and call record as ``GeminiBaseline``, so ``baseline.py`` grades both alike.
The model ID, price and SDK client come from the application's Bedrock layer. Differences:

- There is no token count before the call. The reservation charges one token per prompt byte,
  the same conservative bound the application uses, and the reported usage replaces it.
- Claude reports thinking inside its output tokens, so ``thinking_tokens`` stays null.
- Converse names no model version, so ``request_settings`` records the requested model.
- There is no fallback model: an answer always comes from the configured one.
"""

from __future__ import annotations

from datetime import UTC, datetime
from decimal import Decimal
from time import monotonic
from typing import Literal

from botocore.exceptions import ClientError, ConnectTimeoutError, ReadTimeoutError
from pydantic import Field
from pydantic_core import to_jsonable_python
from pydantic_settings import BaseSettings, SettingsConfigDict

from roomcraft_api.config import REPO_ROOT, Settings
from roomcraft_api.llm_bedrock import bedrock_sdk_client
from roomcraft_api.llm_tiers import load_tiers

from .baseline_provider import BedrockGenerationRequest, GenerationCall, GenerationFailure
from .dataset import sha256

# Tokens Bedrock may add around the prompt text itself.
_FRAMING_TOKENS = 1000
_FINISH = {
    "end_turn": "STOP",
    "stop_sequence": "STOP",
    "max_tokens": "MAX_TOKENS",
    "model_context_window_exceeded": "MAX_TOKENS",
}
_FAILURES = {
    400: "INVALID_REQUEST",
    401: "AUTHENTICATION",
    403: "AUTHENTICATION",
    404: "MODEL_UNAVAILABLE",
    408: "PROVIDER_TIMEOUT",
    424: "PROVIDER_UNAVAILABLE",
    429: "RATE_LIMIT",
    500: "PROVIDER_UNAVAILABLE",
    502: "PROVIDER_UNAVAILABLE",
    503: "PROVIDER_UNAVAILABLE",
    504: "PROVIDER_TIMEOUT",
}


class BedrockBaselineSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env", REPO_ROOT / ".env.local"),
        env_prefix="BASELINE_BEDROCK_",
        extra="ignore",
    )
    # Working assumption, pending team confirmation: the app's balanced Claude model (Sonnet).
    model: str = Field(default_factory=lambda: load_tiers().tiers["claude"]["balanced"].primary)
    spend_cap_usd: Decimal = Field(default=Decimal("0.25"), gt=0, le=10)
    max_requests: int = Field(default=3, gt=0, le=1000)
    timeout_s: int = Field(default=60, gt=0, le=120)
    max_prompt_bytes: int = Field(default=100000, gt=0, le=500000)
    max_output_tokens: int = Field(default=4096, gt=0, le=32768)
    effort: Literal["low", "medium", "high"] = "low"


def _failure(exc: Exception) -> tuple[str, int | None]:
    """A fixed code and HTTP status, never the SDK message."""
    if isinstance(exc, (ReadTimeoutError, ConnectTimeoutError)):
        return "PROVIDER_TIMEOUT", None
    if not isinstance(exc, ClientError):
        return "PROVIDER_ERROR", None
    status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
    status = status if type(status) is int else None
    if exc.response.get("Error", {}).get("Code") == "ServiceQuotaExceededException":
        return "RATE_LIMIT", status  # Bedrock sends this one as HTTP 400.
    return _FAILURES.get(status, "PROVIDER_ERROR"), status


class BedrockBaseline:
    """One instance owns the complete sequential run budget; the SDK client never retries."""

    def __init__(self, application: Settings, config: BedrockBaselineSettings) -> None:
        self.config = config
        self.model = config.model
        self.region = application.bedrock_region
        self.accounted_usd = Decimal(0)
        self.attempts = 0
        self.terminal_error: str | None = None
        info = load_tiers().models.get(self.model)
        if info is None or info.family != "claude":
            raise GenerationFailure("UNSUPPORTED_GENERATION_MODEL")
        self.input_price, self.output_price = info.usd_prices(datetime.now(UTC).date())
        self.price_fetched = info.price_fetched
        if not application.aws_bearer_token_bedrock:
            raise GenerationFailure("MISSING_CREDENTIAL")
        self.client = bedrock_sdk_client(application, "bedrock-runtime", config.timeout_s)

    def __enter__(self) -> BedrockBaseline:
        return self

    def __exit__(self, *_: object) -> None:
        self.client.close()

    @property
    def identity(self) -> dict:
        """Non-secret provider facts for the run manifest."""
        return {
            "provider": "bedrock",
            "model": self.model,
            "model_revision": None,  # Converse does not report one.
            "region": self.region,
            "input_usd_per_million_tokens": str(self.input_price),
            "output_usd_per_million_tokens": str(self.output_price),
            "price_fetched": self.price_fetched.isoformat(),
            "settings": self.config.model_dump(mode="json"),
        }

    def generate(self, prompt: str) -> GenerationCall:
        """Reserve and call once; account for reported usage and preserve visible output."""
        start = monotonic()
        settings = self.config
        size = len(prompt.encode())
        call = GenerationCall(
            outcome="not_attempted", prompt_sha256=sha256(prompt.encode()), elapsed_s=0
        )
        if self.terminal_error:
            call.error_code = self.terminal_error
            return call
        if self.attempts >= settings.max_requests:
            call.error_code = "REQUEST_LIMIT"
            return call
        if not prompt or size > settings.max_prompt_bytes:
            call.error_code = "PROMPT_SIZE"
            return call
        input_bound = size + _FRAMING_TOKENS
        reservation = self._usd(input_bound, settings.max_output_tokens)
        if self.accounted_usd + reservation > settings.spend_cap_usd:
            call.error_code = "SPEND_LIMIT"
            return call
        self.attempts += 1
        self.accounted_usd += reservation
        call.accounted_usd, call.cost_basis = reservation, "conservative_reservation"
        call.generation_attempted = True
        call.request_settings = BedrockGenerationRequest(
            model=self.model,
            region=self.region,
            timeout_s=settings.timeout_s,
            max_output_tokens=settings.max_output_tokens,
            effort=settings.effort,
        )
        try:
            # No temperature: the registered Claude profiles reject it.
            response = self.client.converse(
                modelId=self.model,
                messages=[{"role": "user", "content": [{"text": prompt}]}],
                inferenceConfig={"maxTokens": settings.max_output_tokens},
                outputConfig={"effort": settings.effort},
            )
        except Exception as exc:
            call.outcome = "provider_error"
            call.error_code, call.http_status = _failure(exc)
            self.terminal_error = call.error_code
            call.elapsed_s = monotonic() - start
            return call
        call.elapsed_s = monotonic() - start
        self._record_reply(call, response)
        self._settle(call, response.get("usage") or {}, input_bound, reservation)
        return call

    def _usd(self, input_tokens: int, output_tokens: int) -> Decimal:
        return (input_tokens * self.input_price + output_tokens * self.output_price) / 1000000

    @staticmethod
    def _record_reply(call: GenerationCall, response: dict) -> None:
        """Keep the visible reply in the shape the graders and the pairing already read."""
        message = (response.get("output") or {}).get("message")
        if not message:
            call.outcome = "blocked_or_missing"
            return
        stop = response.get("stopReason")
        call.finish_reason = _FINISH.get(stop, stop)
        parts = [
            to_jsonable_python(block, bytes_mode="base64")
            for block in message.get("content") or []
            if "reasoningContent" not in block  # Hidden thinking, excluded as for Gemini.
        ]
        call.raw_candidates.append(
            {"stop_reason": stop, "finish_reason": call.finish_reason, "parts": parts}
        )
        call.raw_text = "".join(part.get("text", "") for part in parts)
        text_only = all(set(part) == {"text"} for part in parts)
        if call.finish_reason == "STOP" and call.raw_text and text_only:
            call.outcome = "ok"
        elif call.finish_reason == "MAX_TOKENS":
            call.outcome = "truncated"
        else:
            call.outcome = "unsupported_response"

    def _settle(
        self, call: GenerationCall, usage: dict, input_bound: int, reservation: Decimal
    ) -> None:
        """Replace the reservation only with complete usage that fits inside it."""
        tokens = [usage.get("inputTokens"), usage.get("outputTokens")]
        if (
            all(type(value) is int and value >= 0 for value in tokens)
            and tokens[0] <= input_bound
            and tokens[1] <= self.config.max_output_tokens
            and usage.get("totalTokens") == sum(tokens)
            # The request asks for no caching, whose tokens have other prices.
            and not usage.get("cacheReadInputTokens")
            and not usage.get("cacheWriteInputTokens")
        ):
            call.prompt_tokens, call.candidate_tokens = tokens
            cost = self._usd(*tokens)
            self.accounted_usd += cost - reservation
            call.accounted_usd, call.cost_basis = cost, "reported_tokens"
        else:
            call.error_code = "USAGE_UNCONFIRMED"
            self.terminal_error = call.error_code
