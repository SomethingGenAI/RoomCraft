"""Bounded paid Bedrock calls for offline baseline experiments; no tools or retry/repair loop.

Same interface and record shape as ``GeminiBaseline`` (``baseline_provider.py``, unchanged), so
``baseline.py`` grades both alike. Differences, recorded in each run's manifest:

- Bedrock has no token counter for these Claude models, so ``counted_input_tokens`` stays
  null; the reservation assumes ``max_input_tokens`` and the reported usage is checked after.
- No JSON mode: Converse structured output needs a schema, and the Gemini baseline sent only
  a JSON MIME type. The prompt asks for JSON; a reply in prose counts as malformed.
- ``raw_candidates`` holds one entry in the shape the graders read (``finish_reason``,
  ``parts[].text``), plus the provider's own ``stop_reason``.
- Per-call ``request_settings`` (a Gemini-only record) stays null; ``BedrockBaseline.identity``
  goes into the manifest instead.
"""

from __future__ import annotations

from decimal import Decimal
from time import monotonic
from typing import Literal

from botocore.exceptions import ClientError
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

from roomcraft_api.config import REPO_ROOT, Settings
from roomcraft_api.llm_bedrock import bedrock_credentials_available, bedrock_sdk_client
from roomcraft_api.llm_tiers import model_info

from .baseline_provider import GenerationCall, GenerationFailure
from .dataset import sha256

_FINISH = {"end_turn": "STOP", "stop_sequence": "STOP", "max_tokens": "MAX_TOKENS"}
_FAILURES = {
    "ValidationException": "INVALID_REQUEST",
    "AccessDeniedException": "AUTHENTICATION",
    "UnrecognizedClientException": "AUTHENTICATION",
    "ResourceNotFoundException": "MODEL_UNAVAILABLE",
    "ThrottlingException": "RATE_LIMIT",
    "ServiceQuotaExceededException": "RATE_LIMIT",
    "InternalServerException": "PROVIDER_UNAVAILABLE",
    "ServiceUnavailableException": "PROVIDER_UNAVAILABLE",
    "ModelNotReadyException": "PROVIDER_UNAVAILABLE",
    "ModelTimeoutException": "PROVIDER_TIMEOUT",
}


class BedrockBaselineSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env", REPO_ROOT / ".env.local"),
        env_prefix="BASELINE_BEDROCK_",
        extra="ignore",
    )
    model: str = "eu.anthropic.claude-haiku-5-5"
    # Unset: the tier file's on-demand price for ``model``.
    input_usd_per_million_tokens: Decimal | None = Field(default=None, gt=0)
    output_usd_per_million_tokens: Decimal | None = Field(default=None, gt=0)
    spend_cap_usd: Decimal = Field(default=Decimal("0.05"), gt=0, le=10)
    max_requests: int = Field(default=3, gt=0, le=1000)
    timeout_s: float = Field(default=60, gt=0, le=120, allow_inf_nan=False)
    max_prompt_bytes: int = Field(default=100000, gt=0, le=500000)
    max_input_tokens: int = Field(default=20000, gt=0, le=100000)
    max_output_tokens: int = Field(default=4096, gt=0, le=32768)
    effort: Literal["low", "medium", "high"] | None = "low"
    temperature: float | None = Field(default=None, ge=0, le=1, allow_inf_nan=False)


def _failure_code(exc: Exception) -> str:
    if isinstance(exc, ClientError):
        return _FAILURES.get(str(exc.response.get("Error", {}).get("Code")), "PROVIDER_ERROR")
    return "PROVIDER_ERROR"


def _http_status(exc: Exception) -> int | None:
    if isinstance(exc, ClientError):
        status = exc.response.get("ResponseMetadata", {}).get("HTTPStatusCode")
        return status if type(status) is int else None
    return None


class BedrockBaseline:
    """One instance owns the complete sequential run budget; botocore retries are disabled."""

    provider = "bedrock"

    def __init__(
        self, application: Settings, config: BedrockBaselineSettings, *, client: object = None
    ) -> None:
        self.config = config
        self.model = config.model
        self.accounted_usd = Decimal(0)
        self.attempts = 0
        self.terminal_error: str | None = None
        info = model_info(self.model)
        if info is None or info.provider != "bedrock":
            raise GenerationFailure("UNSUPPORTED_GENERATION_MODEL")
        input_price = config.input_usd_per_million_tokens or info.usd_per_mtok_input
        output_price = config.output_usd_per_million_tokens or info.usd_per_mtok_output
        if input_price is None or output_price is None:
            raise GenerationFailure("PRICING_UNCONFIRMED")
        self.input_price, self.output_price = input_price, output_price
        if client is None:
            if not bedrock_credentials_available(application):
                raise GenerationFailure("MISSING_CREDENTIAL")
            client = bedrock_sdk_client(
                application, "bedrock-runtime", max(1, int(config.timeout_s))
            )
        self.client = client
        self.region = application.aws_region

    @property
    def identity(self) -> dict:
        """Non-secret request settings for the run manifest."""
        return {
            "provider": self.provider,
            "model": self.model,
            "region": self.region,
            "input_usd_per_million_tokens": str(self.input_price),
            "output_usd_per_million_tokens": str(self.output_price),
            "settings": self.config.model_dump(mode="json"),
        }

    def __enter__(self) -> BedrockBaseline:
        return self

    def __exit__(self, *_: object) -> None:
        close = getattr(self.client, "close", None)
        if close is not None:
            close()

    def _request(self, prompt: str) -> dict:
        settings = self.config
        inference: dict = {"maxTokens": settings.max_output_tokens}
        if settings.temperature is not None:
            inference["temperature"] = settings.temperature
        request: dict = {
            "modelId": self.model,
            "messages": [{"role": "user", "content": [{"text": prompt}]}],
            "inferenceConfig": inference,
        }
        if settings.effort is not None:
            request["outputConfig"] = {"effort": settings.effort}
        return request

    def generate(self, prompt: str) -> GenerationCall:
        """Reserve and call once; account for reported usage and preserve visible output."""
        start = monotonic()
        call = GenerationCall(
            outcome="not_attempted", prompt_sha256=sha256(prompt.encode()), elapsed_s=0
        )
        settings = self.config
        if self.terminal_error:
            call.error_code = self.terminal_error
            return call
        if self.attempts >= settings.max_requests:
            call.error_code = "REQUEST_LIMIT"
            return call
        if not prompt or len(prompt.encode()) > settings.max_prompt_bytes:
            call.error_code = "PROMPT_SIZE"
            return call
        reservation = (
            Decimal(settings.max_input_tokens) * self.input_price
            + Decimal(settings.max_output_tokens) * self.output_price
        ) / 1000000
        if self.accounted_usd + reservation > settings.spend_cap_usd:
            call.error_code = "SPEND_LIMIT"
            return call
        self.attempts += 1
        self.accounted_usd += reservation
        call.accounted_usd, call.cost_basis = reservation, "conservative_reservation"
        call.generation_attempted = True
        try:
            response = self.client.converse(**self._request(prompt))
        except Exception as exc:
            call.outcome, call.error_code = "provider_error", _failure_code(exc)
            call.http_status = _http_status(exc)
            self.terminal_error = call.error_code
            call.elapsed_s = monotonic() - start
            return call
        call.elapsed_s = monotonic() - start
        message = (response.get("output") or {}).get("message") or {}
        blocks = message.get("content") or []
        stop = response.get("stopReason")
        if message:
            call.raw_candidates.append(
                {
                    "stop_reason": stop,
                    "finish_reason": _FINISH.get(stop, stop),
                    "parts": [
                        {"text": b["text"]} if "text" in b else {"unsupported_block": sorted(b)}
                        for b in blocks
                    ],
                }
            )
        if len(call.raw_candidates) == 1:
            raw = call.raw_candidates[0]
            call.finish_reason = raw["finish_reason"]
            call.raw_text = "".join(part.get("text", "") for part in raw["parts"])
            text_only = all(set(part) == {"text"} for part in raw["parts"])
            call.outcome = (
                "ok"
                if call.finish_reason == "STOP" and call.raw_text and text_only
                else "truncated"
                if call.finish_reason == "MAX_TOKENS"
                else "unsupported_response"
            )
        else:
            call.outcome = "blocked_or_missing"
        usage = response.get("usage") or {}
        tokens = [usage.get("inputTokens"), usage.get("outputTokens")]
        if (
            all(type(value) is int and value >= 0 for value in tokens)
            and tokens[0] <= settings.max_input_tokens
            and tokens[1] <= settings.max_output_tokens
            and usage.get("totalTokens") == sum(tokens)
        ):
            # Claude on Bedrock reports thinking inside output tokens.
            call.prompt_tokens, call.candidate_tokens, call.thinking_tokens = (*tokens, 0)
            cost = (
                Decimal(tokens[0]) * self.input_price + Decimal(tokens[1]) * self.output_price
            ) / 1000000
            self.accounted_usd += cost - reservation
            call.accounted_usd, call.cost_basis = cost, "reported_tokens"
        else:
            call.error_code = "USAGE_UNCONFIRMED"
            self.terminal_error = call.error_code
        return call
