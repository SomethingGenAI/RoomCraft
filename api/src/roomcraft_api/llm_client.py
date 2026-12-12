"""Text-generation clients with a connection fallback (ROO-95, ROO-97).

``LLMClient`` holds everything that is the same for every provider; subclasses only translate
requests and responses for one SDK. ``make_llm_client`` picks the subclass from
``LLM_PROVIDER``: ``GeminiClient`` here, ``BedrockClient`` in ``llm_bedrock``. Callers pass the
provider-neutral types from ``llm_types``.

Models come from settings (see .env.example and ``llm_tiers.json``):

- ``LLM_MODEL`` (the tier's primary model) answers every chat task first.
- ``LLM_FALLBACK_MODEL`` is used only when the primary model cannot be
  reached (team choice, ROO-97). A slow failure (timeout, HTTP 408/504) switches to it at
  once, because another wait of ``LLM_TIMEOUT_S`` would break K6 (<= 30 s per edit). A fast
  "busy" failure (network error, HTTP 429/500/502/503) is first retried up to
  ``LLM_MAX_RETRIES`` times with a short backoff. It is never used because an answer was wrong
  or malformed; callers validate output with Pydantic and handle that separately.
- The section 7 Pro model (after two failed revision rounds) is chosen by the orchestrator, not
  here: it passes ``model=...`` for that call. It has no setting until its ID is confirmed.

Each call returns which model answered, token usage and latency, for the cost split (ROO-98)
and the K6 request log. Prompts, answers and credentials are never logged.

Embeddings are not done here: the catalogue retrieval (PR #19/#29) has its own embedding
provider. Both reserve from the same ``PlanCostLedger`` (ROO-109, api_cost.py) when the caller
passes one: before **every** attempt here, including busy retries and the fallback model, the
client reserves ``LLM_ATTEMPT_RESERVE_EUR``. A known cost (usage and prices) settles the
reservation; a failed call or missing usage keeps it, because the provider may still bill.
When the ledger refuses, no request is sent (``LLMSpendLimitError``).

With a ``deadline`` (a ``time.monotonic()`` value, the request's time budget), every attempt's
timeout is cut to the time left, and no attempt or retry backoff starts with less than
``MIN_ATTEMPT_S`` left (``LLMDeadlineError``). A request already sent therefore cannot overrun
the budget by up to ``LLM_TIMEOUT_S`` (K6). A timeout caused by such a shortened limit says
nothing about the model, so it neither moves on to the fallback nor starts a cooldown.

After the primary model fails (it timed out or stayed busy), it cools down for
``LLM_PRIMARY_COOLDOWN_S`` seconds (default 60): calls go to the fallback first, so an outage
does not cost one timeout per agent turn (K6). The primary is still tried if the fallback fails.

Tools are never executed by an SDK (Tutorial 07: the model only proposes tool calls). For
Gemini, automatic function calling is always off; the SDK would otherwise run Python callables
passed as tools by itself, bypassing the orchestrator's whitelist dispatcher, argument checks,
revision limit and cost log.
"""

from __future__ import annotations

import importlib
import json
import logging
import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from threading import Lock
from typing import Any, ClassVar

from google import genai
from google.genai import errors, types
from pydantic_core import to_jsonable_python

from .api_cost import ApiCostLimit, CostReservation, PlanCostLedger
from .config import Settings, get_settings
from .llm_types import (
    Contents,
    GenerationConfig,
    Message,
    ToolCall,
    ToolCallIssue,
    ToolSpec,
)

logger = logging.getLogger(__name__)

# HTTP codes that mean "service unavailable right now", so retrying or falling back can help.
# Slow codes cost a full timeout each, so they go straight to the fallback model.
SLOW_HTTP_CODES = frozenset({408, 504})
BUSY_HTTP_CODES = frozenset({429, 500, 502, 503})
RETRYABLE_HTTP_CODES = SLOW_HTTP_CODES | BUSY_HTTP_CODES
# Shortest useful attempt: with less time left before the deadline, no request is sent.
MIN_ATTEMPT_S = 1.0


class LLMConfigError(RuntimeError):
    """The client cannot be built, e.g. GEMINI_API_KEY is missing."""


class LLMRequestError(RuntimeError):
    """The request was rejected (e.g. 400 bad request, 403 key not allowed). No fallback.

    ``requests_sent`` counts every request of this call, busy retries before the rejection
    included, for the K6 log.
    """

    def __init__(self, message: str, *, requests_sent: int = 1) -> None:
        super().__init__(message)
        self.requests_sent = requests_sent


class LLMUnavailableError(RuntimeError):
    """Every model failed with connection problems. The outcome is unknown, not infeasible."""

    def __init__(self, attempts: list[Attempt]) -> None:
        self.attempts = attempts
        summary = ", ".join(f"{a.model}: {a.error}" for a in attempts)
        super().__init__(f"No model reachable after {len(attempts)} attempts ({summary})")

    @property
    def requests_sent(self) -> int:
        return len(self.attempts)  # every failed attempt was a request sent


class LLMDeadlineError(RuntimeError):
    """The caller's deadline left too little time for another attempt, or cut one short.

    Not an outage: the model may be fine, the request's time budget is used up.
    ``requests_sent`` counts every request of this call, the cut-short one included.
    """

    def __init__(self, attempts: list[Attempt]) -> None:
        self.attempts = attempts
        super().__init__(f"Time budget used up after {len(attempts)} failed attempts")

    @property
    def requests_sent(self) -> int:
        return len(self.attempts)


class LLMSpendLimitError(RuntimeError):
    """The operation's API spend allowance cannot cover another attempt; nothing was sent.

    A call whose reported cost pushes the total over the allowance still returns its answer
    (it is already paid for). The overrun stays charged, so the next attempt raises this.
    """

    def __init__(self, message: str, *, sent: bool, requests_sent: int | None = None) -> None:
        super().__init__(message)
        self.sent = sent  # False: refused before the request, so this attempt cost nothing
        # Requests this call sent, failed retries before the refusal included.
        self.requests_sent = int(sent) if requests_sent is None else requests_sent


def plan_cost_ledger(settings: Settings) -> PlanCostLedger:
    """One ledger for one operation (an intake request or a planning request).

    Pass the same ledger to every generation call and to the embedding producer of that
    operation; a new ledger per call would reset the allowance.
    """
    return PlanCostLedger(
        Decimal(str(settings.session_spend_cap_eur)), usd_to_eur=settings.api_usd_to_eur
    )


def attempt_cost_eur(usage: Usage, settings: Settings, model: str = "") -> Decimal | None:
    """Cost of one answered attempt from reported usage, or None when it is unknown.

    A provider sent no usage when every count is 0: that is unknown, not free. Thinking tokens
    are billed as output; tool-use prompt tokens as input. Cached tokens are charged at the
    full input price, which can only overestimate. Prices: ``Settings.model_prices_eur``.
    """
    prices = settings.model_prices_eur(model or settings.llm_model)
    if prices is None or usage.prompt_tokens == 0:
        return None
    input_price, output_price = prices
    input_tokens = usage.prompt_tokens + usage.tool_use_prompt_tokens
    output_tokens = usage.output_tokens + usage.thinking_tokens
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000


@dataclass(frozen=True)
class Attempt:
    """One failed call; kept for logs and K6 evidence (no prompt content)."""

    model: str
    error: str


@dataclass(frozen=True)
class Usage:
    """Token counts as reported by the provider. Thinking tokens are billed as output."""

    prompt_tokens: int = 0
    cached_tokens: int = 0
    output_tokens: int = 0
    thinking_tokens: int = 0
    tool_use_prompt_tokens: int = 0


@dataclass(frozen=True)
class LLMResult:
    """A call that reached a model. ``response`` keeps the raw SDK object for evidence.

    ``finish_reason`` is normalised across providers: "STOP" (complete), "MAX_TOKENS" (cut
    off), "SAFETY" (blocked) or the provider's own value. Only "STOP" means a complete
    answer; callers still validate the content with Pydantic.

    ``tool_calls`` are the proposed calls; ``assistant_message`` is the model's turn for the
    conversation history (None when the model sent no content). ``tool_call_issue`` flags
    calls the provider marked as unfinished ("partial") or that disagree with the turn's
    content ("mismatch").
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
    tool_calls: tuple[ToolCall, ...] = ()
    assistant_message: Message | None = None
    tool_call_issue: ToolCallIssue | None = None


@dataclass(frozen=True)
class Parsed:
    """What a provider subclass extracts from one answered response."""

    text: str | None
    finish_reason: str | None
    usage: Usage
    tool_calls: tuple[ToolCall, ...] = ()
    assistant_message: Message | None = None
    tool_call_issue: ToolCallIssue | None = None


@dataclass(frozen=True)
class Prepared:
    """A request translated for one provider.

    ``size_bytes`` is checked against LLM_MAX_INPUT_BYTES. ``timeout_s`` is the caller's
    shorter per-call timeout, or None for the client default (LLM_TIMEOUT_S).
    """

    payload: Any
    size_bytes: int
    timeout_s: float | None = None


class LLMClient(ABC):
    """Retries, fallback, cooldown, deadlines and spend accounting for every provider.

    Build once and reuse. Subclasses implement the hooks below for one SDK.
    """

    provider: ClassVar[str]

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        retry_delay_s: float = 1.0,
        cooldown_s: float | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.settings = settings or get_settings()
        self._client_lock = Lock()
        self._retry_delay_s = retry_delay_s
        if cooldown_s is None:
            cooldown_s = self.settings.llm_primary_cooldown_s
        self._cooldown_s = cooldown_s
        self._sleep = sleep
        self._clock = clock
        self._cooling_until: dict[str, float] = {}

    # Provider hooks -------------------------------------------------------------------------

    @abstractmethod
    def _prepare(self, contents: object, config: object) -> Prepared:
        """Translate the request. Must not send anything or need credentials."""

    @abstractmethod
    def _ensure_ready(self) -> None:
        """Build the SDK client; raise LLMConfigError when credentials are missing."""

    @abstractmethod
    def _send(self, prepared: Prepared, model: str, timeout_s: float | None) -> object:
        """Send one request. ``timeout_s`` None means the client default."""

    @abstractmethod
    def _parse(self, response: object) -> Parsed: ...

    @abstractmethod
    def _is_retryable(self, exc: Exception) -> bool: ...

    @abstractmethod
    def _is_slow(self, exc: Exception) -> bool:
        """A failure that already used up the timeout; retrying the same model wastes K6 time."""

    @abstractmethod
    def _describe(self, exc: Exception) -> str:
        """Short error label for logs, without request content."""

    @abstractmethod
    def close(self) -> None:
        """Close an initialized SDK transport; an unused client needs no construction."""

    # Shared logic ---------------------------------------------------------------------------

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
        contents: Contents | object,
        *,
        purpose: str,
        config: GenerationConfig | object = None,
        model: str | None = None,
        prompt_id: str | None = None,
        ledger: PlanCostLedger | None = None,
        deadline: float | None = None,
    ) -> LLMResult:
        """Generate content. ``purpose`` labels the call for the cost split, e.g. "agent".

        Raises LLMRequestError for rejected requests and LLMUnavailableError when no model
        could be reached. Never returns a result from a failed call. With ``ledger``, every
        attempt reserves first; LLMSpendLimitError means the allowance is used up. With
        ``deadline`` (``time.monotonic()``), LLMDeadlineError means the time budget is used up.
        """
        prepared = self._prepare(contents, config)
        if prepared.size_bytes > self.settings.llm_max_input_bytes:
            raise LLMRequestError("Generation input exceeds LLM_MAX_INPUT_BYTES", requests_sent=0)
        attempt_timeout_s = self.settings.llm_timeout_s
        if prepared.timeout_s is not None:
            attempt_timeout_s = min(attempt_timeout_s, prepared.timeout_s)
        default_timeout = attempt_timeout_s if prepared.timeout_s is not None else None
        self._ensure_ready()  # missing credentials are a local LLMConfigError, not a rejection
        bound = self._attempt_bound() if ledger is not None else None
        failed: list[Attempt] = []
        primary = model or self.settings.llm_model
        models = self.models_in_order(model)
        if models[0] != primary:
            logger.info("llm_primary_cooling_down purpose=%s model=%s", purpose, primary)
        for model_id in models:
            for attempt in range(self.settings.llm_max_retries + 1):
                if attempt:
                    delay = self._retry_delay_s * 2 ** (attempt - 1)
                    self._time_left(deadline, delay, purpose, failed)
                    self._sleep(delay)
                left = self._time_left(deadline, 0.0, purpose, failed)
                call_timeout = default_timeout
                cut_short = left is not None and left < attempt_timeout_s
                if cut_short:
                    call_timeout = left
                ticket = self._reserve(ledger, bound, purpose, failed)
                started = time.monotonic()
                try:
                    response = self._send(prepared, model_id, call_timeout)
                except Exception as exc:
                    if ledger is not None and ticket is not None:
                        ledger.settle(ticket, None)  # the provider may still bill: keep it
                    if not self._is_retryable(exc):
                        logger.warning(
                            "llm_rejected purpose=%s model=%s error=%s",
                            purpose,
                            model_id,
                            self._describe(exc),
                        )
                        raise LLMRequestError(
                            f"{model_id} rejected the request: {exc}",
                            requests_sent=len(failed) + 1,
                        ) from exc
                    failed.append(Attempt(model=model_id, error=self._describe(exc)))
                    logger.warning(
                        "llm_retryable purpose=%s model=%s attempt=%d error=%s",
                        purpose,
                        model_id,
                        attempt + 1,
                        self._describe(exc),
                    )
                    if self._is_slow(exc):
                        if cut_short:
                            # Our own shortened limit ran out: the budget is gone, and the
                            # model is not known to be slow, so no fallback and no cooldown.
                            logger.warning(
                                "llm_deadline purpose=%s stage=attempt failed_attempts=%d",
                                purpose,
                                len(failed),
                            )
                            raise LLMDeadlineError(failed) from exc
                        break  # next model now; no second timeout on this one
                    continue
                self._cooling_until.pop(model_id, None)
                parsed = self._parse(response)
                usage = parsed.usage
                if ledger is not None and ticket is not None:
                    try:
                        ledger.settle(ticket, attempt_cost_eur(usage, self.settings, model_id))
                    except ApiCostLimit:
                        # The overrun stays charged, so the next reservation is refused and no
                        # further call is sent. This answer is already paid for: keep it.
                        logger.warning(
                            "llm_spend_overrun purpose=%s model=%s stage=settle answer_kept=true",
                            purpose,
                            model_id,
                        )
                result = LLMResult(
                    text=parsed.text,
                    model=model_id,
                    purpose=purpose,
                    usage=usage,
                    latency_s=time.monotonic() - started,
                    used_fallback=model_id != primary,
                    finish_reason=parsed.finish_reason,
                    prompt_id=prompt_id,
                    failed_attempts=list(failed),
                    response=response,
                    tool_calls=parsed.tool_calls,
                    assistant_message=parsed.assistant_message,
                    tool_call_issue=parsed.tool_call_issue,
                )
                logger.info(
                    "llm_call provider=%s purpose=%s prompt=%s model=%s fallback=%s finish=%s "
                    "latency_s=%.2f prompt_tokens=%d output_tokens=%d thinking_tokens=%d",
                    self.provider,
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

    def _time_left(
        self, deadline: float | None, wait_s: float, purpose: str, failed: list[Attempt]
    ) -> float | None:
        """Seconds left for an attempt after waiting ``wait_s``; None without a deadline.

        Raises LLMDeadlineError, before anything is sent or reserved, when less than
        ``MIN_ATTEMPT_S`` would be left.
        """
        if deadline is None:
            return None
        left = deadline - self._clock() - wait_s
        if left < MIN_ATTEMPT_S:
            logger.warning(
                "llm_deadline purpose=%s stage=before_attempt failed_attempts=%d",
                purpose,
                len(failed),
            )
            raise LLMDeadlineError(list(failed))
        return left

    def with_ledger(self, ledger: PlanCostLedger) -> LedgerBoundClient:
        """This client with every call charged to ``ledger``, e.g. for one planning request."""
        return LedgerBoundClient(self, ledger)

    def _attempt_bound(self) -> Decimal:
        bound = self.settings.llm_attempt_reserve_eur
        if bound is None:
            # Contract (docs/api-cost-accounting.md): a missing bound blocks paid calls.
            raise LLMConfigError("LLM_ATTEMPT_RESERVE_EUR is not set (see .env.example).")
        return bound

    @staticmethod
    def _reserve(
        ledger: PlanCostLedger | None,
        bound: Decimal | None,
        purpose: str,
        failed: list[Attempt],
    ) -> CostReservation | None:
        if ledger is None or bound is None:
            return None
        try:
            return ledger.reserve("generation", bound)
        except ApiCostLimit:
            logger.warning(
                "llm_spend_limit purpose=%s stage=reserve failed_attempts=%d", purpose, len(failed)
            )
            raise LLMSpendLimitError(
                "The API spend allowance is used up", sent=False, requests_sent=len(failed)
            ) from None


def json_size(value: object) -> int:
    """Encoded size of a JSON-able request, for the LLM_MAX_INPUT_BYTES check."""
    return len(
        json.dumps(
            to_jsonable_python(value, exclude_none=True, bytes_mode="base64"),
            ensure_ascii=False,
        ).encode("utf-8")
    )


# Gemini ---------------------------------------------------------------------------------------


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


def _first_content(response: object) -> object | None:
    candidates = getattr(response, "candidates", None) or []
    return getattr(candidates[0], "content", None) if candidates else None


def _text_from(response: object) -> str | None:
    """Answer text from the first candidate's text parts, skipping thoughts and tool calls.

    Reading ``response.text`` instead makes the SDK warn on every function-call turn.
    """
    parts = getattr(_first_content(response), "parts", None) or []
    texts = [p.text for p in parts if getattr(p, "text", None) and not getattr(p, "thought", None)]
    return "".join(texts) if texts else None


def _finish_reason_from(response: object) -> str | None:
    candidates = getattr(response, "candidates", None) or []
    reason = getattr(candidates[0], "finish_reason", None) if candidates else None
    if reason is None:
        return None
    return str(getattr(reason, "value", reason))


def _gemini_tool_calls(
    response: object, content: object | None
) -> tuple[tuple[ToolCall, ...], ToolCallIssue | None]:
    """Proposed calls, and whether Gemini marked any unfinished or they differ from content."""
    calls = list(getattr(response, "function_calls", None) or [])
    content_calls = [
        part.function_call
        for part in getattr(content, "parts", None) or []
        if getattr(part, "function_call", None) is not None
    ]
    issue: ToolCallIssue | None = None
    if any(
        getattr(call, "will_continue", None) not in (None, False)
        or getattr(call, "partial_args", None)
        for call in [*calls, *content_calls]
    ):
        issue = "partial"
    elif calls != content_calls:
        issue = "mismatch"
    neutral = tuple(
        ToolCall(name=call.name or "", args=call.args, id=call.id or None) for call in calls
    )
    return neutral, issue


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


def _with_timeout(
    config: types.GenerateContentConfig, timeout_s: float
) -> types.GenerateContentConfig:
    """``config`` with this request's HTTP timeout; the SDK applies it over the client default."""
    options = (config.http_options or types.HttpOptions()).model_copy(
        update={"timeout": max(1, int(timeout_s * 1000))}
    )
    return config.model_copy(update={"http_options": options})


def gemini_tools(tools: tuple[ToolSpec, ...]) -> list[types.Tool]:
    return [
        types.Tool(
            function_declarations=[
                types.FunctionDeclaration(
                    name=tool.name,
                    description=tool.description,
                    parameters_json_schema=tool.parameters,
                )
                for tool in tools
            ]
        )
    ]


def gemini_config(config: GenerationConfig) -> types.GenerateContentConfig:
    """The Gemini SDK config for a neutral ``GenerationConfig``."""
    fields: dict[str, Any] = {
        "system_instruction": config.system,
        "temperature": config.temperature,
        "max_output_tokens": config.max_output_tokens,
    }
    if config.tools:
        fields["tools"] = gemini_tools(config.tools)
        if config.force_tools:
            fields["tool_config"] = types.ToolConfig(
                function_calling_config=types.FunctionCallingConfig(
                    mode=types.FunctionCallingConfigMode.ANY,
                    allowed_function_names=list(config.force_tools),
                )
            )
    if config.json_schema is not None:
        fields["response_mime_type"] = "application/json"
        fields["response_json_schema"] = config.json_schema
    if config.timeout_s is not None:
        fields["http_options"] = types.HttpOptions(timeout=max(1, int(config.timeout_s * 1000)))
    return types.GenerateContentConfig(**{k: v for k, v in fields.items() if v is not None})


def gemini_contents(contents: object) -> object:
    """Neutral messages as Gemini ``Content``; strings and SDK objects pass unchanged."""
    if not isinstance(contents, list) or not all(isinstance(m, Message) for m in contents):
        return contents
    out: list[types.Content] = []
    for message in contents:
        if message.role == "assistant" and isinstance(message.provider_raw, types.Content):
            out.append(message.provider_raw)  # unchanged: keeps thought signatures
            continue
        parts: list[types.Part] = []
        if message.text:
            parts.append(types.Part.from_text(text=message.text))
        for call in message.tool_calls:
            parts.append(
                types.Part(
                    function_call=types.FunctionCall(id=call.id, name=call.name, args=call.args)
                )
            )
        for result in message.tool_results:
            part = types.Part.from_function_response(name=result.name, response=result.response)
            if result.id and part.function_response is not None:
                part.function_response.id = result.id
            parts.append(part)
        role = "model" if message.role == "assistant" else "user"
        out.append(types.Content(role=role, parts=parts))
    return out


def parse_gemini_response(response: object) -> Parsed:
    """Text, normalised tool calls, finish reason and usage of one Gemini response."""
    content = _first_content(response)
    text = _text_from(response)
    calls, issue = _gemini_tool_calls(response, content)
    message = None
    if content is not None:
        message = Message(role="assistant", text=text, tool_calls=calls, provider_raw=content)
    return Parsed(
        text=text,
        finish_reason=_finish_reason_from(response),
        usage=_usage_from(response),
        tool_calls=calls,
        assistant_message=message,
        tool_call_issue=issue,
    )


class GeminiClient(LLMClient):
    """Calls Gemini through ``google-genai``. Also accepts Gemini SDK contents and configs."""

    provider = "gemini"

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
        super().__init__(
            settings, retry_delay_s=retry_delay_s, cooldown_s=cooldown_s, sleep=sleep, clock=clock
        )
        self._client = client

    @property
    def client(self) -> genai.Client:
        # Sync planning requests may reach an unused shared client concurrently.
        with self._client_lock:
            if self._client is None:
                key = self.settings.gemini_api_key
                if key is None or not key.get_secret_value():
                    raise LLMConfigError("GEMINI_API_KEY is not set (see .env.example).")
                # SDK retries stay off; the generation loop owns retries and accounting.
                self._client = genai.Client(
                    api_key=key.get_secret_value(),
                    http_options=types.HttpOptions(
                        timeout=int(self.settings.llm_timeout_s * 1000),
                        retry_options=types.HttpRetryOptions(attempts=1),
                    ),
                )
            return self._client

    def close(self) -> None:
        with self._client_lock:
            client = self._client
            self._client = None
            if client is not None:
                client.close()

    def _ensure_ready(self) -> None:
        self.client  # noqa: B018 - builds the SDK client or raises LLMConfigError

    def _prepare(self, contents: object, config: object) -> Prepared:
        if isinstance(config, GenerationConfig):
            config = gemini_config(config)
        contents = gemini_contents(contents)
        safe_config = without_automatic_function_calling(config)
        if self.settings.llm_thinking_level is not None:
            safe_config = safe_config.model_copy(
                update={
                    "thinking_config": types.ThinkingConfig(
                        thinking_level=types.ThinkingLevel(self.settings.llm_thinking_level.upper())
                    )
                }
            )
        # Preserve caller tools/thought signatures, but callers cannot expand output/spend.
        safe_config = safe_config.model_copy(
            update={
                "max_output_tokens": min(
                    safe_config.max_output_tokens or self.settings.llm_max_output_tokens,
                    self.settings.llm_max_output_tokens,
                ),
                "candidate_count": 1,
                "http_options": (safe_config.http_options or types.HttpOptions()).model_copy(
                    update={"retry_options": types.HttpRetryOptions(attempts=1)}
                ),
            }
        )
        # The SDK converts Python tool declarations to schemas before sending. Count that
        # schema too, without executing the callable or enabling automatic function calls.
        size_config = safe_config.model_copy(
            update={
                "tools": [
                    types.Tool(
                        function_declarations=[
                            types.FunctionDeclaration.from_callable_with_api_option(
                                api_option="GEMINI_API", callable=tool
                            )
                        ]
                    )
                    if callable(tool)
                    else tool
                    for tool in safe_config.tools or []
                ]
            }
        )
        size = json_size({"contents": contents, "config": size_config})
        timeout_s = None
        if safe_config.http_options.timeout is not None:
            timeout_s = safe_config.http_options.timeout / 1000
        return Prepared(payload=(contents, safe_config), size_bytes=size, timeout_s=timeout_s)

    def _send(self, prepared: Prepared, model: str, timeout_s: float | None) -> object:
        contents, config = prepared.payload
        if timeout_s is not None:
            config = _with_timeout(config, timeout_s)
        return self.client.models.generate_content(model=model, contents=contents, config=config)

    def _parse(self, response: object) -> Parsed:
        return parse_gemini_response(response)

    def _is_retryable(self, exc: Exception) -> bool:
        if isinstance(exc, errors.APIError):
            return exc.code in RETRYABLE_HTTP_CODES
        return isinstance(exc, _TRANSPORT_ERRORS)

    def _is_slow(self, exc: Exception) -> bool:
        if isinstance(exc, errors.APIError):
            return exc.code in SLOW_HTTP_CODES
        return isinstance(exc, _TIMEOUT_ERRORS)

    def _describe(self, exc: Exception) -> str:
        if isinstance(exc, errors.APIError):
            return f"HTTP {exc.code} {exc.status or ''}".strip()
        return type(exc).__name__


def llm_configured(settings: Settings) -> bool:
    """Whether ``LLM_PROVIDER`` has credentials, without building a client or sending."""
    if settings.llm_provider == "bedrock":
        from .llm_bedrock import bedrock_credentials_available

        return bedrock_credentials_available(settings)
    key = settings.gemini_api_key
    return key is not None and bool(key.get_secret_value())


def make_llm_client(settings: Settings | None = None) -> LLMClient:
    """The client for ``LLM_PROVIDER``. Nothing is sent and no credential is read yet."""
    settings = settings or get_settings()
    if settings.llm_provider == "bedrock":
        from .llm_bedrock import BedrockClient  # boto3 loads only when Bedrock is used

        return BedrockClient(settings)
    return GeminiClient(settings)


class LedgerBoundClient:
    """An LLMClient view that charges every call to one ledger; shares cooldown state."""

    def __init__(self, client: LLMClient, ledger: PlanCostLedger) -> None:
        self.client = client
        self.ledger = ledger

    def generate(
        self,
        contents: Contents | object,
        *,
        purpose: str,
        config: GenerationConfig | object = None,
        model: str | None = None,
        prompt_id: str | None = None,
        deadline: float | None = None,
    ) -> LLMResult:
        return self.client.generate(
            contents,
            purpose=purpose,
            config=config,
            model=model,
            prompt_id=prompt_id,
            ledger=self.ledger,
            deadline=deadline,
        )
