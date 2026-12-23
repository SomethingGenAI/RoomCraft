"""Confirms Gemini access and model IDs: `uv run python -m roomcraft_api.check_llm` (free)."""

import sys

from .config import get_settings
from .llm_client import LLMConfigError
from .llm_factory import make_llm_client


def main() -> int:
    settings = get_settings()
    client = make_llm_client(settings)
    try:
        available = client.available_models()
    except LLMConfigError as error:
        print(error)
        return 1
    finally:
        client.close()
    for model in filter(
        None, [settings.llm_model, settings.llm_fallback_model, settings.embedding_model]
    ):
        print(f"{model}: {'available' if model in available else 'NOT available'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
