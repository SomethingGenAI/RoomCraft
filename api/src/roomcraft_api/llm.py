"""JSON-schema calls for the wish intake, on top of the shared LLMClient (llm_client.py)."""

from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated, Any, Protocol

from fastapi import Depends, HTTPException

from .api_cost import PlanCostLedger
from .config import Settings, get_settings
from .llm_client import (
    LLMClient,
    LLMConfigError,
    LLMRequestError,
    LLMSpendLimitError,
    LLMUnavailableError,
    attempt_cost_eur,
)
from .llm_factory import llm_configuration_error, make_llm_client
from .llm_messages import GenerationConfig, Usage


@dataclass(frozen=True)
class LLMResult:
    text: str
    model: str
    latency_ms: int
    prompt_tokens: int | None
    output_tokens: int | None  # candidates plus thinking tokens, both billed as output
    # Requests sent for this answer: busy retries and the fallback included. Only the answering
    # request reports usage, so the tokens above cover it alone when this is more than 1.
    requests: int = 1
    cached_tokens: int = 0
    cache_write_tokens: int = 0


class LLMError(Exception):
    """The model call failed or did not complete; not a JSON validation problem.

    ``requests_sent`` counts the requests the failed call sent (retries and fallback included).
    """

    def __init__(self, message: str = "", *, requests_sent: int = 1) -> None:
        super().__init__(message)
        self.requests_sent = requests_sent


class SpendLimitReached(LLMError):
    """The request's API spend allowance is used up; no further model call is sent.

    ``sent`` is False when this attempt was refused before any request was made.
    """

    def __init__(self, *, sent: bool, requests_sent: int | None = None) -> None:
        super().__init__(
            "spend_limit", requests_sent=int(sent) if requests_sent is None else requests_sent
        )
        self.sent = sent


class ModelNotConfigured(LLMError):
    """Local configuration is missing (API key or the per-attempt cost bound); nothing sent."""

    def __init__(self, message: str = "model_not_configured", *, requests_sent: int = 0) -> None:
        super().__init__(message, requests_sent=requests_sent)


class JsonLLM(Protocol):
    def generate_json(
        self, prompt: str, schema: dict[str, Any], *, ledger: PlanCostLedger | None = None
    ) -> LLMResult: ...


class ProviderJsonLLM:
    """JSON calls through the shared LLMClient, so intake gets its retries and fallback."""

    def __init__(self, settings: Settings, client: LLMClient | None = None) -> None:
        if error := llm_configuration_error(settings):
            raise ValueError(error)
        self._settings = settings
        self._client = client or make_llm_client(settings, task="intake")

    def generate_json(
        self, prompt: str, schema: dict[str, Any], *, ledger: PlanCostLedger | None = None
    ) -> LLMResult:
        s = self._settings
        config = GenerationConfig(
            json_schema=schema,
            temperature=s.llm_temperature,
            max_output_tokens=s.llm_max_output_tokens,
        )
        try:
            result = self._client.generate(
                prompt, purpose="wish_intake", config=config, ledger=ledger
            )
        except LLMSpendLimitError as error:
            raise SpendLimitReached(sent=error.sent, requests_sent=error.requests_sent) from error
        except LLMConfigError as error:
            raise ModelNotConfigured("model_not_configured") from error
        except (LLMRequestError, LLMUnavailableError) as error:
            raise LLMError(type(error).__name__, requests_sent=error.requests_sent) from error
        if result.finish_reason != "STOP":
            # The client has already settled every sent attempt. Withhold incomplete text
            # without retrying it as malformed JSON or changing its charged cost/usage.
            raise LLMError(
                "Model response did not finish with STOP",
                requests_sent=len(result.failed_attempts) + 1,
            )
        usage = result.usage
        # The client reports 0 when the provider sent no usage; that is unknown, not free.
        output = usage.output_tokens + usage.thinking_tokens
        return LLMResult(
            text=result.text or "",
            model=result.model,  # the fallback model when it answered
            latency_ms=round(result.latency_s * 1000),
            prompt_tokens=usage.prompt_tokens or None,
            cached_tokens=usage.cached_tokens,
            cache_write_tokens=usage.cache_write_tokens,
            output_tokens=output or None,
            requests=len(result.failed_attempts) + 1,
        )


# Existing integrations import this name directly.
GeminiJsonLLM = ProviderJsonLLM


def cost_eur(result: LLMResult, settings: Settings) -> float | None:
    """API cost from token counts and configured prices; None when anything is unknown."""
    if result.prompt_tokens is None or result.output_tokens is None:
        return None
    usage = Usage(
        prompt_tokens=result.prompt_tokens,
        output_tokens=result.output_tokens,
        cached_tokens=result.cached_tokens,
        cache_write_tokens=result.cache_write_tokens,
    )
    cost = attempt_cost_eur(usage, settings, result.model)
    return float(cost) if cost is not None else None


@lru_cache
def _default_llm() -> ProviderJsonLLM:
    return ProviderJsonLLM(get_settings())


def get_llm(settings: Annotated[Settings, Depends(get_settings)]) -> JsonLLM:
    """FastAPI dependency; tests override it with a fake."""
    if llm_configuration_error(settings):
        raise HTTPException(503, "The language model is not configured.")
    return _default_llm()
