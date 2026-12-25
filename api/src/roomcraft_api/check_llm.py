"""List configured generation and embedding models without sending any prompts."""

import sys
from contextlib import closing

from .config import get_settings
from .llm_client import LLMConfigError
from .llm_factory import make_llm_client
from .llm_gemini import GeminiClient


def main() -> int:
    settings = get_settings()
    try:
        with closing(make_llm_client(settings)) as client:
            available = client.available_models()
            intake = settings.models_for("intake")
            names = dict.fromkeys(client.models_in_order() + [intake.primary, intake.fallback])
            listed = {name: name in available for name in names if name}
    except LLMConfigError as error:
        print(error)
        return 1
    for model, found in listed.items():
        print(f"{model}: {'available' if found else 'NOT available'}")

    # Embeddings still use Google. Report their setup separately from Bedrock text.
    if settings.llm_family != "gemini":
        try:
            with closing(GeminiClient(settings)) as gemini:
                available = gemini.available_models()
        except LLMConfigError as error:
            print(f"{settings.embedding_model}: {error}")
            return 1
    embedded = settings.embedding_model in available
    print(f"{settings.embedding_model}: {'available' if embedded else 'NOT available'}")
    # Preserve the Gemini CLI's historical exit status for a missing fallback.
    return int(settings.llm_family != "gemini" and not (all(listed.values()) and embedded))


if __name__ == "__main__":
    sys.exit(main())
