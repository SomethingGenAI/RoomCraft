"""JSON-schema calls for the wish intake, on top of the shared GeminiClient (llm_client.py)."""

from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated, Any, Protocol

from fastapi import Depends, HTTPException
from google.genai import types

from .config import Settings, get_settings
from .llm_client import GeminiClient, LLMConfigError, LLMRequestError, LLMUnavailableError


@dataclass(frozen=True)
class LLMResult:
    text: str
    model: str
    latency_ms: int
    prompt_tokens: int | None
    output_tokens: int | None  # candidates plus thinking tokens, both billed as output


class LLMError(Exception):
    """The model call failed (timeout, quota, server error); not a validation problem."""


class JsonLLM(Protocol):
    def generate_json(self, prompt: str, schema: dict[str, Any]) -> LLMResult: ...


class GeminiJsonLLM:
    """JSON calls through the shared GeminiClient, so intake gets its retries and fallback."""

    def __init__(self, settings: Settings, client: GeminiClient | None = None) -> None:
        if settings.gemini_api_key is None:
            raise ValueError("GEMINI_API_KEY is not set")
        self._settings = settings
        self._client = client or GeminiClient(settings)

    def generate_json(self, prompt: str, schema: dict[str, Any]) -> LLMResult:
        s = self._settings
        config = types.GenerateContentConfig(
            response_mime_type="application/json",
            response_json_schema=schema,
            temperature=s.llm_temperature,
            max_output_tokens=s.llm_max_output_tokens,
        )
        try:
            result = self._client.generate(prompt, purpose="wish_intake", config=config)
        except (LLMConfigError, LLMRequestError, LLMUnavailableError) as error:
            raise LLMError(type(error).__name__) from error
        usage = result.usage
        # GeminiClient reports 0 when Gemini sent no usage; that is unknown, not free.
        output = usage.output_tokens + usage.thinking_tokens
        return LLMResult(
            text=result.text or "",
            model=result.model,  # the fallback model when it answered
            latency_ms=round(result.latency_s * 1000),
            prompt_tokens=usage.prompt_tokens or None,
            output_tokens=output or None,
        )


def cost_eur(result: LLMResult, settings: Settings) -> float | None:
    """API cost from token counts and configured prices; None when anything is unknown."""
    prices = (settings.llm_price_input_eur_per_mtok, settings.llm_price_output_eur_per_mtok)
    if None in prices or result.prompt_tokens is None or result.output_tokens is None:
        return None
    return (result.prompt_tokens * prices[0] + result.output_tokens * prices[1]) / 1_000_000


@lru_cache
def _gemini() -> GeminiJsonLLM:
    return GeminiJsonLLM(get_settings())


def get_llm(settings: Annotated[Settings, Depends(get_settings)]) -> JsonLLM:
    """FastAPI dependency; tests override it with a fake."""
    if settings.gemini_api_key is None:
        raise HTTPException(503, "The language model is not configured.")
    return _gemini()
