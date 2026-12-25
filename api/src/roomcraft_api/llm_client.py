"""Text generation with per-attempt cost accounting and a configured fallback.

``LLMClient.generate`` enforces request limits across all attempts. Each provider
translates a single attempt and classifies failures.
Only the application dispatcher may run tools.

Retry busy connections with backoff. A full timeout goes straight to the fallback.
If the request deadline shortened the timeout, stop without penalising the model.
Never retry malformed output here. Callers validate it separately.
"""

from __future__ import annotations

import logging
import time
from abc import ABC, abstractmethod
from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Literal

from .api_cost import ApiCostLimit, CostReservation, PlanCostLedger
from .config import MIN_ATTEMPT_S, Settings, get_settings
from .llm_messages import Contents, GenerationConfig, Message, Usage
from .llm_tiers import Task, load_tiers

logger = logging.getLogger(__name__)


class LLMConfigError(RuntimeError):
    """The provider configuration is missing or invalid."""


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
    """The effective timeout was too short to start an attempt, or the deadline cut one short.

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


def attempt_cost_eur(usage: Usage, settings: Settings, model: str | None = None) -> Decimal | None:
    """Cost of one answered attempt from reported usage, or None when it is unknown.

    The provider sent no usage when every count is 0: that is unknown, not free. Thinking tokens are
    billed as output; tool-use prompt tokens as input. Automatic cache rates apply when available.
    Otherwise reads use the full input price and unpriced writes retain the reservation.
    """
    # Legacy Gemini callers omitted the model. Bedrock always needs the actual tier.
    if model is None:
        if settings.llm_family != "gemini":
            return None
        model = settings.models_for("planning").primary
    prices = settings.model_prices_eur(model)
    if prices is None or usage.prompt_tokens == 0:
        return None
    input_price, output_price = prices
    input_tokens = usage.prompt_tokens + usage.tool_use_prompt_tokens
    output_tokens = usage.output_tokens + usage.thinking_tokens
    cost = input_tokens * input_price + output_tokens * output_price
    if usage.cached_tokens or usage.cache_write_tokens:
        model_info = load_tiers().models.get(model)
        rate = settings.api_usd_to_eur
        if model_info and model_info.usd_per_mtok_cache_read and rate:
            cost += usage.cached_tokens * (model_info.usd_per_mtok_cache_read * rate - input_price)
        if usage.cache_write_tokens:
            if not model_info or not model_info.usd_per_mtok_cache_write or not rate:
                return None
            cost += usage.cache_write_tokens * (
                model_info.usd_per_mtok_cache_write * rate - input_price
            )
    return cost / 1_000_000


@dataclass(frozen=True)
class Attempt:
    """One failed call; kept for logs and K6 evidence (no prompt content)."""

    model: str
    error: str


@dataclass(frozen=True)
class LLMResult:
    """A call that reached a model. ``response`` keeps the raw SDK object for evidence.

    ``finish_reason`` is normalised across providers: "STOP" (complete), "MAX_TOKENS" (cut
    off), "SAFETY" (blocked) or the provider's own value. Only "STOP" means a complete
    answer; callers still validate the content with Pydantic.

    ``assistant_message`` holds the proposed calls and any state needed for the next turn.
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
    response: Any = field(default=None, repr=False)
    assistant_message: Message | None = None


@dataclass(frozen=True)
class PreparedRequest[Payload]:
    """A request translated for one provider.

    ``size_bytes`` is checked against LLM_MAX_INPUT_BYTES. ``timeout_s`` is the caller's
    shorter per-call timeout, or None for the client default (LLM_TIMEOUT_S).
    """

    payload: Payload
    size_bytes: int
    timeout_s: float | None = None


class LLMClient[Payload](ABC):
    """Retries, fallback, cooldown, deadlines and spend accounting for every provider.

    Build once and reuse. Subclasses implement the hooks below for one SDK.
    """

    def __init__(
        self,
        settings: Settings | None = None,
        *,
        task: Task = "planning",
        retry_delay_s: float = 1.0,
        cooldown_s: float | None = None,
        sleep: Callable[[float], None] = time.sleep,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.settings = settings or get_settings()
        self.models = self.settings.models_for(task)
        self._retry_delay_s = retry_delay_s
        if cooldown_s is None:
            cooldown_s = self.settings.llm_primary_cooldown_s
        self._cooldown_s = cooldown_s
        self._sleep = sleep
        self._clock = clock
        self._cooling_until: dict[str, float] = {}

    @staticmethod
    @abstractmethod
    def configuration_error(settings: Settings) -> str | None:
        """Return a missing credential message without opening a transport."""

    @abstractmethod
    def _prepare(
        self, contents: Contents, config: GenerationConfig | None
    ) -> PreparedRequest[Payload]:
        """Translate the request. Must not send anything or need credentials."""

    @abstractmethod
    def _ensure_ready(self) -> None:
        """Build the SDK client; raise LLMConfigError when credentials are missing."""

    @abstractmethod
    def _send(self, prepared: PreparedRequest[Payload], model: str, timeout_s: float) -> object:
        """Send one request within the shared attempt timeout."""

    @abstractmethod
    def _parse(self, response: object) -> tuple[Message | None, str | None, Usage]:
        """Return the assistant turn, finish reason and token usage."""

    @abstractmethod
    def _classify_error(self, exc: Exception) -> tuple[Literal["slow", "busy", "rejected"], str]:
        """Return the failure kind and a safe log label without request content."""

    @abstractmethod
    def available_models(self) -> set[str]:
        """List model IDs without sending a generation request."""

    @abstractmethod
    def close(self) -> None:
        """Close an initialized SDK transport; an unused client needs no construction."""

    def is_cooling_down(self, model: str) -> bool:
        return self._clock() < self._cooling_until.get(model, float("-inf"))

    def models_in_order(self, model: str | None = None) -> list[str]:
        """Primary model (or the override), then the configured fallback if it differs.

        While the primary cools down after a failure, the fallback goes first.
        """
        primary = model or self.models.primary
        fallback = self.models.fallback
        if not fallback or fallback == primary:
            return [primary]
        return [fallback, primary] if self.is_cooling_down(primary) else [primary, fallback]

    def generate(
        self,
        contents: Contents,
        *,
        purpose: str,
        config: GenerationConfig | None = None,
        model: str | None = None,
        prompt_id: str | None = None,
        ledger: PlanCostLedger | None = None,
        deadline: float | None = None,
    ) -> LLMResult:
        """Generate content. ``purpose`` labels the call for the cost split, e.g. "agent".

        Raises LLMRequestError for rejected requests and LLMUnavailableError when no model
        could be reached. Never returns a result from a failed call. With ``ledger``, every
        attempt reserves first; LLMSpendLimitError means the allowance is used up.
        LLMDeadlineError means the effective attempt window was too short or the request's
        ``deadline`` (``time.monotonic()``) cut an attempt short.
        """
        prepared = self._prepare(contents, config)
        if prepared.size_bytes > self.settings.llm_max_input_bytes:
            raise LLMRequestError("Generation input exceeds LLM_MAX_INPUT_BYTES", requests_sent=0)
        cap_s = self.settings.llm_timeout_s
        if prepared.timeout_s is not None:
            cap_s = min(cap_s, prepared.timeout_s)
        self._ensure_ready()  # missing credentials are a local LLMConfigError, not a rejection
        failed: list[Attempt] = []
        primary = model or self.models.primary
        models = self.models_in_order(model)
        if models[0] != primary:
            logger.info("llm_primary_cooling_down purpose=%s model=%s", purpose, primary)
        for index, model_id in enumerate(models):
            next_model = models[index + 1] if index + 1 < len(models) else None
            bound = self._attempt_bound(model_id) if ledger is not None else None
            for attempt in range(self.settings.llm_max_retries + 1):
                # Recheck before backoff: a failed call can consume its entire reservation.
                # The next model must still reserve its own bound on this same ledger.
                if (
                    ledger is not None
                    and bound is not None
                    and ledger.accounted_eur + bound > ledger.cap_eur
                ):
                    remaining = ledger.cap_eur - ledger.accounted_eur
                    if next_model and self._attempt_bound(next_model) <= remaining:
                        logger.info(
                            "llm_model_switch purpose=%s from=%s to=%s reason=insufficient_reserve "
                            "remaining_eur=%s required_eur=%s",
                            purpose,
                            model_id,
                            next_model,
                            remaining,
                            bound,
                        )
                        break
                    # No affordable model. Let the ledger reject this attempt without sleeping.
                elif attempt and self._retry_delay_s:
                    delay = self._retry_delay_s * 2 ** (attempt - 1)
                    self._attempt_timeout(cap_s, deadline, delay, purpose, failed)
                    self._sleep(delay)
                timeout_s = self._attempt_timeout(cap_s, deadline, 0.0, purpose, failed)
                ticket = self._reserve(ledger, bound, purpose, failed)
                started = time.monotonic()
                try:
                    response = self._send(prepared, model_id, timeout_s)
                except Exception as exc:
                    if ledger is not None and ticket is not None:
                        ledger.settle(ticket, None)  # the provider may still bill: keep it
                    kind, error = self._classify_error(exc)
                    if kind == "rejected":
                        logger.warning(
                            "llm_rejected purpose=%s model=%s error=%s",
                            purpose,
                            model_id,
                            error,
                        )
                        raise LLMRequestError(
                            f"{model_id} rejected the request: {exc}",
                            requests_sent=len(failed) + 1,
                        ) from exc
                    failed.append(Attempt(model=model_id, error=error))
                    logger.warning(
                        "llm_retryable purpose=%s model=%s attempt=%d error=%s",
                        purpose,
                        model_id,
                        attempt + 1,
                        error,
                    )
                    if kind == "slow":
                        if timeout_s < cap_s:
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
                message, finish_reason, usage = self._parse(response)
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
                    text=message.text if message else None,
                    model=model_id,
                    purpose=purpose,
                    usage=usage,
                    latency_s=time.monotonic() - started,
                    used_fallback=model_id != primary,
                    finish_reason=finish_reason,
                    prompt_id=prompt_id,
                    failed_attempts=list(failed),
                    response=response,
                    assistant_message=message,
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
            # Skipping a healthy model for this request must not penalize later requests.
            if failed and model_id != self.models.fallback and self._cooldown_s > 0:
                self._cooling_until[model_id] = self._clock() + self._cooldown_s
        raise LLMUnavailableError(failed)

    def _attempt_timeout(
        self,
        cap_s: float,
        deadline: float | None,
        wait_s: float,
        purpose: str,
        failed: list[Attempt],
    ) -> float:
        """Bound the next attempt, accounting for an optional deadline and any planned backoff."""
        timeout_s = cap_s if deadline is None else min(cap_s, deadline - self._clock() - wait_s)
        if timeout_s < MIN_ATTEMPT_S:
            logger.warning(
                "llm_deadline purpose=%s stage=before_attempt failed_attempts=%d",
                purpose,
                len(failed),
            )
            raise LLMDeadlineError(list(failed))
        return timeout_s

    def with_ledger(self, ledger: PlanCostLedger) -> LedgerBoundClient:
        """This client with every call charged to ``ledger``, e.g. for one planning request."""
        return LedgerBoundClient(self, ledger)

    def _attempt_bound(self, model: str) -> Decimal:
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


class LedgerBoundClient:
    """An LLMClient view that charges every call to one ledger; shares cooldown state."""

    def __init__(self, client: LLMClient, ledger: PlanCostLedger) -> None:
        self.client = client
        self.ledger = ledger

    def generate(
        self,
        contents: Contents,
        *,
        purpose: str,
        config: GenerationConfig | None = None,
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
