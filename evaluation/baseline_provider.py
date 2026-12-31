"""Bounded paid Gemini calls for offline baseline experiments; no tools or retry/repair loop."""

from __future__ import annotations

from datetime import UTC, date, datetime
from decimal import Decimal
from time import monotonic
from typing import Literal

from google import genai
from google.genai import types
from pydantic import Field, SerializerFunctionWrapHandler, model_serializer
from pydantic_settings import BaseSettings, SettingsConfigDict

from roomcraft_api.config import REPO_ROOT, Settings
from roomcraft_schema.common import StrictModel

from .dataset import sha256


class BaselineSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env", REPO_ROOT / ".env.local"),
        env_prefix="BASELINE_",
        extra="ignore",
    )
    model_revision: str = "3.0"
    pricing_model: str = "gemini-3.8-flash"
    pricing_valid_until: date = date(2026, 12, 31)
    input_usd_per_million_tokens: Decimal = Field(default=Decimal("0.75"), gt=0)
    output_usd_per_million_tokens: Decimal = Field(default=Decimal("3.75"), gt=0)
    spend_cap_usd: Decimal = Field(default=Decimal("0.05"), gt=0, le=10)
    max_requests: int = Field(default=3, gt=0, le=1000)
    timeout_s: float = Field(default=60, gt=0, le=120, allow_inf_nan=False)
    max_prompt_bytes: int = Field(default=100000, gt=0, le=500000)
    max_input_tokens: int = Field(default=20000, gt=0, le=100000)
    max_output_tokens: int = Field(default=4096, gt=0, le=32768)
    api_version: Literal["v1", "v1beta"] | None = "v1"
    thinking_level: Literal["low", "medium", "high"] | None = "low"
    # Retained only to read historical records or detect an unmigrated environment.
    # Supplying either for a new 3.8 execution fails before client construction.
    thinking_budget: int | None = Field(default=None, ge=0, le=32768)
    temperature: float | None = Field(default=None, ge=0, le=2, allow_inf_nan=False)
    seed: int = Field(default=0, ge=0, le=2147483647)

    @classmethod
    def from_record(cls, value: object) -> BaselineSettings:
        """Read complete recorded settings without applying today's environment/defaults."""
        if isinstance(value, cls):
            value = value.model_dump(mode="json")
        current = set(cls.model_fields)
        additions = {"api_version", "thinking_level"}
        if not isinstance(value, dict) or set(value) not in (current, current - additions):
            raise ValueError("recorded baseline settings must supply every field and no extras")
        return cls(_env_file=None, **{**dict.fromkeys(additions), **value})

    @model_serializer(mode="wrap")
    def _recorded_settings(self, handler: SerializerFunctionWrapHandler) -> dict:
        value = handler(self)
        # Historical settings did not record these controls. Null means unknown, not v1/LOW.
        if value.get("api_version") is None and value.get("thinking_level") is None:
            value.pop("api_version", None)
            value.pop("thinking_level", None)
        return value


class GenerationFailure(Exception):
    """Only a fixed sanitized code, never an SDK message or credential-bearing URL."""


class GenerationRequest(StrictModel):
    """Non-secret settings actually supplied for a generation attempt."""

    model: str
    api_version: Literal["v1", "v1beta"]
    timeout_ms: int = Field(gt=0)
    sdk_attempts: Literal[1] = 1
    max_output_tokens: int = Field(gt=0)
    thinking_level: Literal["low", "medium", "high"]
    seed: int
    response_mime_type: Literal["application/json"] = "application/json"

    def sdk_config(self) -> types.GenerateContentConfig:
        """Only documented 3.8 parameters; one candidate is the provider default."""
        return types.GenerateContentConfig(
            seed=self.seed,
            max_output_tokens=self.max_output_tokens,
            response_mime_type=self.response_mime_type,
            thinking_config=types.ThinkingConfig(
                thinking_level=self.thinking_level, include_thoughts=False
            ),
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )


class BedrockGenerationRequest(StrictModel):
    """Non-secret settings actually supplied for a Bedrock attempt."""

    provider: Literal["bedrock"] = "bedrock"
    model: str
    region: str
    timeout_s: int = Field(gt=0)
    sdk_attempts: Literal[1] = 1
    max_output_tokens: int = Field(gt=0)
    effort: Literal["low", "medium", "high"]


class GenerationCall(StrictModel):
    outcome: str
    prompt_sha256: str
    elapsed_s: float
    generation_attempted: bool = False
    raw_text: str | None = None
    raw_candidates: list[dict] = Field(default_factory=list)
    prompt_feedback: dict | None = None
    finish_reason: str | None = None
    response_model_version: str | None = None
    counted_input_tokens: int | None = None
    prompt_tokens: int | None = None
    candidate_tokens: int | None = None
    thinking_tokens: int | None = None
    accounted_usd: Decimal = Decimal(0)
    cost_basis: Literal["no_generation", "reported_tokens", "conservative_reservation"] = (
        "no_generation"
    )
    error_code: str | None = None
    http_status: int | None = None
    request_settings: GenerationRequest | BedrockGenerationRequest | None = None

    @model_serializer(mode="wrap")
    def _preserve_historical_call(self, handler: SerializerFunctionWrapHandler) -> dict:
        value = handler(self)
        if value.get("request_settings") is None:
            value.pop("request_settings", None)
        return value


def _failure_code(exc: Exception) -> str:
    return {
        400: "INVALID_REQUEST",
        401: "AUTHENTICATION",
        402: "CREDITS_EXHAUSTED",
        403: "AUTHENTICATION",
        404: "MODEL_UNAVAILABLE",
        429: "RATE_LIMIT",
        500: "PROVIDER_UNAVAILABLE",
        503: "PROVIDER_UNAVAILABLE",
        504: "PROVIDER_TIMEOUT",
    }.get(getattr(exc, "code", None), "PROVIDER_ERROR")


class GeminiBaseline:
    """One instance owns the complete sequential run budget; all SDK retries are disabled."""

    def __init__(self, application: Settings, config: BaselineSettings) -> None:
        config = BaselineSettings.from_record(config)
        self.config = config
        self.model = application.llm_model.removeprefix("models/")
        self.accounted_usd = Decimal(0)
        self.attempts = 0
        self.terminal_error: str | None = None
        if config.thinking_budget is not None or config.temperature is not None:
            raise GenerationFailure("LEGACY_GENERATION_SETTINGS_REQUIRE_MIGRATION")
        if config.api_version is None or config.thinking_level is None:
            raise GenerationFailure("GENERATION_SETTINGS_UNCONFIRMED")
        if self.model != "gemini-3.8-flash":
            raise GenerationFailure("UNSUPPORTED_GENERATION_MODEL")
        if application.gemini_api_key is None or not application.gemini_api_key.get_secret_value():
            raise GenerationFailure("MISSING_CREDENTIAL")
        if (
            self.model != config.pricing_model
            or datetime.now(UTC).date() > config.pricing_valid_until
        ):
            raise GenerationFailure("PRICING_UNCONFIRMED")
        self.client = genai.Client(
            api_key=application.gemini_api_key.get_secret_value(),
            http_options=types.HttpOptions(
                api_version=config.api_version,
                timeout=max(1, int(config.timeout_s * 1000)),
                retry_options=types.HttpRetryOptions(attempts=1),
            ),
        )
        try:
            metadata = self.client.models.get(model=self.model)
            if (
                metadata.name != "models/" + self.model
                or metadata.version != config.model_revision
                or not {"generateContent", "countTokens"} <= set(metadata.supported_actions or [])
                or config.max_input_tokens > (metadata.input_token_limit or 0)
                or config.max_output_tokens > (metadata.output_token_limit or 0)
            ):
                raise GenerationFailure("MODEL_MISMATCH")
        except Exception as exc:
            self.client.close()
            if isinstance(exc, GenerationFailure):
                raise
            raise GenerationFailure(_failure_code(exc)) from None

    def __enter__(self) -> GeminiBaseline:
        return self

    def __exit__(self, *_: object) -> None:
        self.client.close()

    def generate(self, prompt: str) -> GenerationCall:
        """Reserve and call once; account for output/thinking and preserve visible output."""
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
            Decimal(settings.max_input_tokens) * settings.input_usd_per_million_tokens
            + Decimal(settings.max_output_tokens) * settings.output_usd_per_million_tokens
        ) / 1000000
        if self.accounted_usd + reservation > settings.spend_cap_usd:
            call.error_code = "SPEND_LIMIT"
            return call
        self.attempts += 1
        try:
            count = self.client.models.count_tokens(model=self.model, contents=prompt).total_tokens
            if type(count) is not int or not 0 < count <= settings.max_input_tokens:
                raise GenerationFailure("INPUT_TOKEN_LIMIT")
            call.counted_input_tokens = count
        except Exception as exc:
            call.outcome = "count_failed"
            call.error_code = str(exc) if isinstance(exc, GenerationFailure) else _failure_code(exc)
            status = getattr(exc, "code", None)
            call.http_status = status if type(status) is int else None
            call.elapsed_s = monotonic() - start
            return call
        self.accounted_usd += reservation
        call.accounted_usd, call.cost_basis = reservation, "conservative_reservation"
        call.generation_attempted = True
        call.request_settings = GenerationRequest(
            model=self.model,
            api_version=settings.api_version,
            timeout_ms=max(1, int(settings.timeout_s * 1000)),
            max_output_tokens=settings.max_output_tokens,
            thinking_level=settings.thinking_level,
            seed=settings.seed,
        )
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config=call.request_settings.sdk_config(),
            )
        except Exception as exc:
            call.outcome, call.error_code = "provider_error", _failure_code(exc)
            status = getattr(exc, "code", None)
            call.http_status = status if type(status) is int else None
            self.terminal_error = call.error_code
            call.elapsed_s = monotonic() - start
            return call
        call.elapsed_s = monotonic() - start
        call.response_model_version = response.model_version
        if response.prompt_feedback is not None:
            call.prompt_feedback = response.prompt_feedback.model_dump(
                mode="json", exclude_none=True
            )
        for candidate in response.candidates or []:
            parts = candidate.content.parts if candidate.content and candidate.content.parts else []
            call.raw_candidates.append(
                {
                    **candidate.model_dump(mode="json", exclude_none=True, exclude={"content"}),
                    "finish_reason": str(candidate.finish_reason.value)
                    if candidate.finish_reason
                    else None,
                    "parts": [
                        part.model_dump(
                            mode="json", exclude_none=True, exclude={"thought_signature"}
                        )
                        for part in parts
                        if not part.thought
                    ],
                }
            )
        if len(call.raw_candidates) == 1:
            raw = call.raw_candidates[0]
            call.finish_reason = raw["finish_reason"]
            call.raw_text = "".join(part.get("text", "") for part in raw["parts"])
            text_only = all(set(part) <= {"text", "thought"} for part in raw["parts"])
            call.outcome = (
                "ok"
                if call.finish_reason == "STOP" and call.raw_text and text_only
                else "truncated"
                if call.finish_reason == "MAX_TOKENS"
                else "unsupported_response"
            )
        else:
            call.outcome = "blocked_or_missing"
        usage = response.usage_metadata
        tokens = (
            [usage.prompt_token_count, usage.candidates_token_count, usage.thoughts_token_count]
            if usage
            else [None, None, None]
        )
        # No thinking may be reported as absent; input/output counters must be explicit.
        if tokens[2] is None:
            tokens[2] = 0
        if (
            all(type(value) is int and value >= 0 for value in tokens)
            and tokens[0] <= settings.max_input_tokens
            and tokens[1] + tokens[2] <= settings.max_output_tokens
            and type(usage.total_token_count) is int
            and usage.total_token_count == sum(tokens)
            and not (usage.tool_use_prompt_token_count or 0)
        ):
            call.prompt_tokens, call.candidate_tokens, call.thinking_tokens = tokens
            cost = (
                Decimal(tokens[0]) * settings.input_usd_per_million_tokens
                + Decimal(tokens[1] + tokens[2]) * settings.output_usd_per_million_tokens
            ) / 1000000
            self.accounted_usd += cost - reservation
            call.accounted_usd, call.cost_basis = cost, "reported_tokens"
        else:
            call.error_code = "USAGE_UNCONFIRMED"
            self.terminal_error = call.error_code
        return call
