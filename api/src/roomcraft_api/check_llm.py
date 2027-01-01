"""List configured generation and embedding models without sending any prompts."""

import sys
from contextlib import closing

from botocore.exceptions import BotoCoreError, ClientError

from .config import get_settings
from .llm_bedrock import bedrock_sdk_client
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

    # Embedding selection is independent of the generation family.
    if settings.embedding_profile != "gemini":
        model = settings.bedrock_embedding_space().model
        try:
            with closing(
                bedrock_sdk_client(settings, "bedrock", settings.embedding_timeout_s)
            ) as sdk:
                if settings.embedding_profile == "bedrock-titan":
                    details = sdk.get_foundation_model(modelIdentifier=model)["modelDetails"]
                    embedded = (
                        details["modelId"] == model
                        and details["modelLifecycle"]["status"] == "ACTIVE"
                    )
                else:
                    profile = sdk.get_inference_profile(inferenceProfileIdentifier=model)
                    embedded = (
                        profile["inferenceProfileId"] == model and profile["status"] == "ACTIVE"
                    )
        except (LLMConfigError, BotoCoreError, ClientError, KeyError):
            print(f"{model}: discovery failed")
            return 1
        print(f"{model}: {'available' if embedded else 'NOT available'}")
        return int(not embedded or not all(listed.values()))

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
