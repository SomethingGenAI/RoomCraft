"""Confirms model access for LLM_PROVIDER: `uv run python -m roomcraft_api.check_llm` (free).

Lists the models the provider offers to these credentials; nothing is generated. Gemini is
also checked for the embedding model, which stays on Gemini for every provider.
"""

import sys

from google import genai

from .config import Settings, get_settings


def _gemini_models(settings: Settings) -> set[str] | None:
    if settings.gemini_api_key is None:
        return None
    client = genai.Client(api_key=settings.gemini_api_key.get_secret_value())
    return {m.name.removeprefix("models/") for m in client.models.list()}


def _bedrock_models(settings: Settings) -> set[str]:
    from .llm_bedrock import bedrock_sdk_client

    client = bedrock_sdk_client(settings, "bedrock", 30)
    pages = client.get_paginator("list_inference_profiles").paginate(typeEquals="SYSTEM_DEFINED")
    return {p["inferenceProfileId"] for page in pages for p in page["inferenceProfileSummaries"]}


def _report(models: list[str | None], available: set[str]) -> None:
    for model in filter(None, models):
        print(f"{model}: {'available' if model in available else 'NOT available'}")


def main() -> int:
    settings = get_settings()
    print(f"LLM_PROVIDER={settings.llm_provider} LLM_TIER={settings.llm_tier}")
    text_models = [settings.llm_model, settings.llm_fallback_model]
    gemini = _gemini_models(settings)
    if settings.llm_provider == "bedrock":
        _report(text_models, _bedrock_models(settings))
    elif gemini is not None:
        _report(text_models, gemini)
    if gemini is None:
        print("GEMINI_API_KEY is not set (see .env.example); style search needs it.")
        return 1
    _report([settings.embedding_model], gemini)
    return 0


if __name__ == "__main__":
    sys.exit(main())
