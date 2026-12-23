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
        # Embedding calls stay on Gemini even when text generation uses Bedrock.
        if settings.llm_family != "gemini":
            with closing(GeminiClient(settings)) as gemini:
                available = gemini.available_models()
        listed[settings.embedding_model] = settings.embedding_model in available
    except LLMConfigError as error:
        print(error)
        return 1
    for model, found in listed.items():
        print(f"{model}: {'available' if found else 'NOT available'}")
    # Preserve the Gemini CLI's historical exit status for a missing fallback.
    return int(settings.llm_family != "gemini" and not all(listed.values()))


if __name__ == "__main__":
    sys.exit(main())
