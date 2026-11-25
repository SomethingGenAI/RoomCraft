"""Confirms Gemini access and model IDs: `uv run python -m roomcraft_api.check_llm` (free)."""

import sys

from google import genai

from .config import get_settings


def main() -> int:
    settings = get_settings()
    if settings.gemini_api_key is None:
        print("GEMINI_API_KEY is not set (see .env.example).")
        return 1
    client = genai.Client(api_key=settings.gemini_api_key.get_secret_value())
    available = {m.name.removeprefix("models/") for m in client.models.list()}
    for model in filter(
        None, [settings.llm_model, settings.llm_fallback_model, settings.embedding_model]
    ):
        print(f"{model}: {'available' if model in available else 'NOT available'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
