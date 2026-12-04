"""Thin Gemini client for JSON-schema outputs. Settings hold model ID, timeout and retries."""

import time
from dataclasses import dataclass
from functools import lru_cache
from typing import Annotated, Any, Protocol

from fastapi import Depends, HTTPException
from google import genai
from google.genai import types

from .config import Settings, get_settings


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
    def __init__(self, settings: Settings) -> None:
        if settings.gemini_api_key is None:
            raise ValueError("GEMINI_API_KEY is not set")
        self._settings = settings
        self._client = genai.Client(
            api_key=settings.gemini_api_key.get_secret_value(),
            http_options=types.HttpOptions(
                timeout=int(settings.llm_timeout_s * 1000),
                retry_options=types.HttpRetryOptions(attempts=settings.llm_max_retries + 1),
            ),
        )

    def generate_json(self, prompt: str, schema: dict[str, Any]) -> LLMResult:
        s = self._settings
        start = time.monotonic()
        try:
            response = self._client.models.generate_content(
                model=s.llm_model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json",
                    response_json_schema=schema,
                    temperature=s.llm_temperature,
                    max_output_tokens=s.llm_max_output_tokens,
                ),
            )
        except Exception as error:  # SDK raises several error types; callers only need one
            raise LLMError(type(error).__name__) from error
        usage = response.usage_metadata
        output = None
        if usage and usage.candidates_token_count is not None:
            output = usage.candidates_token_count + (usage.thoughts_token_count or 0)
        return LLMResult(
            text=response.text or "",
            model=s.llm_model,
            latency_ms=round((time.monotonic() - start) * 1000),
            prompt_tokens=usage.prompt_token_count if usage else None,
            output_tokens=output,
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
