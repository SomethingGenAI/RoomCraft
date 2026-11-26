"""Gemini text client with a connection fallback (ROO-95, ROO-97).

Models come from settings (see .env.example):

- ``LLM_MODEL`` (gemini-3.8-flash) answers every chat task first (proposal section 7).
- ``LLM_FALLBACK_MODEL`` (gemini-3.1-flash-lite) is used only when the primary model cannot be
  reached. A slow failure (timeout, HTTP 408/504) switches to it at once, because another wait of
  ``LLM_TIMEOUT_S`` would break K6 (<= 30 s per edit). A fast "busy" failure (network error,
  HTTP 429/500/502/503) is first retried up to ``LLM_MAX_RETRIES`` times with a short backoff.
  It is never used because an answer was wrong or malformed; callers validate output with
  Pydantic and handle that separately.
- The section 7 Pro model (after two failed revision rounds) is chosen by the orchestrator, not
  here: it passes ``model=...`` for that call. It has no setting until its ID is confirmed.

Each call returns which model answered, token usage and latency, for the cost split (ROO-98)
and the K6 request log. Prompts, answers and the API key are never logged.

After the primary model fails (it timed out or stayed busy), it cools down for
``LLM_PRIMARY_COOLDOWN_S`` seconds (default 60): calls go to the fallback first, so an outage
does not cost one timeout per agent turn (K6). The primary is still tried if the fallback fails.

Automatic function calling is always off (Tutorial 07: the model only proposes tool calls).
The SDK would otherwise run Python callables passed as tools by itself, bypassing the
orchestrator's whitelist dispatcher, argument checks, revision limit and cost log.
"""

from __future__ import annotations

import importlib
import logging
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from google import genai
from google.genai import errors, types
from pydantic import Field
from pydantic_settings import BaseSettings

from .config import Settings, get_settings

logger = logging.getLogger(__name__)

# HTTP codes that mean "service unavailable right now", so retrying or falling back can help.
# Slow codes cost a full timeout each, so they go straight to the fallback model.
SLOW_HTTP_CODES = frozenset({408, 504})
BUSY_HTTP_CODES = frozenset({429, 500, 502, 503})
RETRYABLE_HTTP_CODES = SLOW_HTTP_CODES | BUSY_HTTP_CODES


class ClientSettings(BaseSettings):
    """Settings only this client uses; same env files as config.Settings."""

    model_config = Settings.model_config
    llm_primary_cooldown_s: float = Field(default=60.0, ge=0)


class LLMConfigError(RuntimeError):
    """The client cannot be built, e.g. GEMINI_API_KEY is missing."""


class LLMRequestError(RuntimeError):
    """The request was rejected (e.g. 400 bad request, 403 key not allowed). No fallback."""


class LLMResponseError(RuntimeError):
    """The service answered, but not in the expected shape (e.g. wrong number of vectors)."""


class LLMUnavailableError(RuntimeError):
    """Every model failed with connection problems. The outcome is unknown, not infeasible."""

    def __init__(self, attempts: list[Attempt]) -> None:
        self.attempts = attempts
        summary = ", ".join(f"{a.model}: {a.error}" for a in attempts)
        super().__init__(f"No Gemini model reachable after {len(attempts)} attempts ({summary})")


@dataclass(frozen=True)
class Attempt:
    """One failed call; kept for logs and K6 evidence (no prompt content)."""

    model: str
    error: str


@dataclass(frozen=True)
class Usage:
    """Token counts as reported by Gemini. Thinking tokens are billed as output."""

    prompt_tokens: int = 0
    cached_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    tool_use_prompt_tokens: int = 0


@dataclass(frozen=True)
class LLMResult:
    """A call that reached a model. ``response`` keeps the raw SDK object for function calls.

    ``finish_reason`` is e.g. "STOP", "MAX_TOKENS" (cut off) or "SAFETY" (blocked). Only "STOP"
    means a complete answer; callers still validate the content with Pydantic.
    """

    text: str | None
    model: str
    purpose: str
    usage: Usage
    latency_s: float
    used_fallback: bool
    finish_reason: str | None = None
    prompt_id: str | None = None  # e.g. "agent_system.v1": evidence of which version ran
    failed_attempts: list[Attempt] = field(default_factory=list)
    response: Any = None


@dataclass(frozen=True)
class EmbedResult:
    """One vector per input text, in input order (``EMBEDDING_MODEL``, no fallback model)."""

    vectors: list[list[float]]
    model: str
    purpose: str
    prompt_tokens: int
    latency_s: float
    failed_attempts: list[Attempt] = field(default_factory=list)


def _exception_classes(name: str) -> tuple[type[BaseException], ...]:
    """``name`` from httpx2 and httpx, whichever is installed.

    google-genai sends requests with httpx2, a fork whose exceptions are not httpx subclasses;
    httpx is only a dev dependency here. Both are checked, as the SDK itself does, and neither
    is imported unconditionally, so a deployment without dev packages still starts.
    """
    classes: list[type[BaseException]] = []
    for module_name in ("httpx2", "httpx"):
        try:
            module = importlib.import_module(module_name)
        except ImportError:
            continue
        cls = getattr(module, name, None)
        if isinstance(cls, type) and issubclass(cls, BaseException):
            classes.append(cls)
    return tuple(classes)


_TRANSPORT_ERRORS = (*_exception_classes("TransportError"), TimeoutError, ConnectionError)
_TIMEOUT_ERRORS = (*_exception_classes("TimeoutException"), TimeoutError)


def _is_retryable(exc: Exception) -> bool:
    if isinstance(exc, errors.APIError):
        return exc.code in RETRYABLE_HTTP_CODES
    return isinstance(exc, _TRANSPORT_ERRORS)


def _is_slow(exc: Exception) -> bool:
    """A failure that already used up the timeout; retrying the same model wastes K6 time."""
    if isinstance(exc, errors.APIError):
        return exc.code in SLOW_HTTP_CODES
    return isinstance(exc, _TIMEOUT_ERRORS)


def _describe(exc: Exception) -> str:
    if isinstance(exc, errors.APIError):
        return f"HTTP {exc.code} {exc.status or ''}".strip()
    return type(exc).__name__


def _usage_from(response: object) -> Usage:
    meta = getattr(response, "usage_metadata", None)
    if meta is None:
        return Usage()

    def count(name: str) -> int:
        return int(getattr(meta, name, None) or 0)

    return Usage(
        prompt_tokens=count("prompt_token_count"),
        cached_tokens=count("cached_content_token_count"),
        output_tokens=count("candidates_token_count"),
        thinking_tokens=count("thoughts_token_count"),
        tool_use_prompt_tokens=count("tool_use_prompt_token_count"),
    )


def _text_from(response: object) -> str | None:
    """Answer text from the first candidate's text parts, skipping thoughts and tool calls.

    Reading ``response.text`` instead makes the SDK warn on every function-call turn.
    """
    candidates = getattr(response, "candidates", None) or []
    content = getattr(candidates[0], "content", None) if candidates else None
    parts = getattr(content, "parts", None) or []
    texts = [p.text for p in parts if getattr(p, "text", None) and not getattr(p, "thought", None)]
    return "".join(texts) if texts else None


def _finish_reason_from(response: object) -> str | None:
    candidates = getattr(response, "candidates", None) or []
    reason = getattr(candidates[0], "finish_reason", None) if candidates else None
    if reason is None:
        return None
    return str(getattr(reason, "value", reason))


_NO_AFC = types.AutomaticFunctionCallingConfig(disable=True, maximum_remote_calls=None)


def without_automatic_function_calling(
    config: types.GenerateContentConfig | dict[str, Any] | None,
) -> types.GenerateContentConfig:
    """Copy of ``config`` with automatic function calling forced off, whatever the caller set."""
    if isinstance(config, types.GenerateContentConfig):
        base = config
    else:
        base = types.GenerateContentConfig.model_validate(config or {})
    return base.model_copy(update={"automatic_function_calling": _NO_AFC})


class GeminiClient:
    """Calls Gemini with retries and the connection fallback. Build once and reuse."""

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        client: genai.Client | None = None,
        retry_delay_s: float = 1.0,
        cooldown_s: float | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.settings = settings or get_settings()
        self._client = client
        self._retry_delay_s = retry_delay_s
        if cooldown_s is None:
            cooldown_s = ClientSettings().llm_primary_cooldown_s
        self._cooldown_s = cooldown_s
        self._sleep = sleep
        self._clock = clock
        self._cooling_until: dict[str, float] = {}

    @property
    def client(self) -> genai.Client:
        if self._client is None:
            key = self.settings.gemini_api_key
            if key is None or not key.get_secret_value():
                raise LLMConfigError("GEMINI_API_KEY is not set (see .env.example).")
            # Retries are done here, not by the SDK, so fallback and logging stay in one place.
            self._client = genai.Client(
                api_key=key.get_secret_value(),
                http_options=types.HttpOptions(timeout=int(self.settings.llm_timeout_s * 1000)),
            )
        return self._client

    def is_cooling_down(self, model: str) -> bool:
        return self._clock() < self._cooling_until.get(model, float("-inf"))

    def models_in_order(self, model: str | None = None) -> list[str]:
        """Primary model (or the override), then the connection fallback if it differs.

        While the primary cools down after a failure, the fallback goes first.
        """
        primary = model or self.settings.llm_model
        fallback = self.settings.llm_fallback_model
        if not fallback or fallback == primary:
            return [primary]
        return [fallback, primary] if self.is_cooling_down(primary) else [primary, fallback]

    def generate(
        self,
        contents: types.ContentListUnionDict,
        *,
        purpose: str,
        config: types.GenerateContentConfig | dict[str, Any] | None = None,
        model: str | None = None,
        prompt_id: str | None = None,
    ) -> LLMResult:
        """Generate content. ``purpose`` labels the call for the cost split, e.g. "agent".

        Raises LLMRequestError for rejected requests and LLMUnavailableError when no model
        could be reached. Never returns a result from a failed call.
        """
        sdk = self.client  # a missing key is a local LLMConfigError, not a rejected request
        safe_config = without_automatic_function_calling(config)
        failed: list[Attempt] = []
        primary = model or self.settings.llm_model
        models = self.models_in_order(model)
        if models[0] != primary:
            logger.info("llm_primary_cooling_down purpose=%s model=%s", purpose, primary)
        for model_id in models:
            for attempt in range(self.settings.llm_max_retries + 1):
                if attempt:
                    self._sleep(self._retry_delay_s * 2 ** (attempt - 1))
                started = time.monotonic()
                try:
                    response = sdk.models.generate_content(
                        model=model_id, contents=contents, config=safe_config
                    )
                except Exception as exc:
                    if not _is_retryable(exc):
                        logger.warning(
                            "llm_rejected purpose=%s model=%s error=%s",
                            purpose,
                            model_id,
                            _describe(exc),
                        )
                        raise LLMRequestError(f"{model_id} rejected the request: {exc}") from exc
                    failed.append(Attempt(model=model_id, error=_describe(exc)))
                    logger.warning(
                        "llm_retryable purpose=%s model=%s attempt=%d error=%s",
                        purpose,
                        model_id,
                        attempt + 1,
                        _describe(exc),
                    )
                    if _is_slow(exc):
                        break  # next model now; no second timeout on this one
                    continue
                self._cooling_until.pop(model_id, None)
                result = LLMResult(
                    text=_text_from(response),
                    model=model_id,
                    purpose=purpose,
                    usage=_usage_from(response),
                    latency_s=time.monotonic() - started,
                    used_fallback=model_id != primary,
                    finish_reason=_finish_reason_from(response),
                    prompt_id=prompt_id,
                    failed_attempts=list(failed),
                    response=response,
                )
                logger.info(
                    "llm_call purpose=%s prompt=%s model=%s fallback=%s finish=%s latency_s=%.2f "
                    "prompt_tokens=%d output_tokens=%d thinking_tokens=%d",
                    purpose,
                    prompt_id,
                    model_id,
                    result.used_fallback,
                    result.finish_reason,
                    result.latency_s,
                    result.usage.prompt_tokens,
                    result.usage.output_tokens,
                    result.usage.thinking_tokens,
                )
                return result
            if model_id != self.settings.llm_fallback_model and self._cooldown_s > 0:
                self._cooling_until[model_id] = self._clock() + self._cooldown_s
        raise LLMUnavailableError(failed)

    def embed(
        self,
        texts: list[str],
        *,
        purpose: str,
        output_dimensionality: int | None = None,
    ) -> EmbedResult:
        """Embed each text separately with ``EMBEDDING_MODEL``.

        There is no fallback model: vectors from another model are not comparable with stored
        ones (proposal section 7). Busy errors are retried; a slow failure (timeout, 504) is not,
        so an outage costs at most one timeout. Each text is sent as its own ``Content``:
        gemini-embedding-2 merges a plain list of strings into a single vector.
        """
        if not texts:
            return EmbedResult([], self.settings.embedding_model, purpose, 0, 0.0)
        sdk = self.client
        model_id = self.settings.embedding_model
        contents = [types.Content(parts=[types.Part.from_text(text=t)]) for t in texts]
        config = types.EmbedContentConfig(output_dimensionality=output_dimensionality)
        failed: list[Attempt] = []
        for attempt in range(self.settings.llm_max_retries + 1):
            if attempt:
                self._sleep(self._retry_delay_s * 2 ** (attempt - 1))
            started = time.monotonic()
            try:
                response = sdk.models.embed_content(
                    model=model_id, contents=contents, config=config
                )
            except Exception as exc:
                if not _is_retryable(exc):
                    raise LLMRequestError(f"{model_id} rejected the request: {exc}") from exc
                failed.append(Attempt(model=model_id, error=_describe(exc)))
                logger.warning(
                    "embed_retryable purpose=%s model=%s attempt=%d error=%s",
                    purpose,
                    model_id,
                    attempt + 1,
                    _describe(exc),
                )
                if _is_slow(exc):
                    break
                continue
            vectors = [list(e.values or []) for e in (response.embeddings or [])]
            if len(vectors) != len(texts) or any(not v for v in vectors):
                raise LLMResponseError(f"expected {len(texts)} vectors, got {len(vectors)}")
            meta = getattr(response, "usage_metadata", None)
            result = EmbedResult(
                vectors=vectors,
                model=model_id,
                purpose=purpose,
                prompt_tokens=int(getattr(meta, "prompt_token_count", None) or 0),
                latency_s=time.monotonic() - started,
                failed_attempts=list(failed),
            )
            logger.info(
                "embed_call purpose=%s model=%s n=%d latency_s=%.2f prompt_tokens=%d",
                purpose,
                model_id,
                len(vectors),
                result.latency_s,
                result.prompt_tokens,
            )
            return result
        raise LLMUnavailableError(failed)
