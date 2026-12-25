"""Select the text provider for application and development callers."""

from .config import Settings
from .llm_client import LLMClient
from .llm_gemini import GeminiClient
from .llm_tiers import Task


def _provider(settings: Settings) -> type[LLMClient]:
    if settings.llm_family == "gemini":
        return GeminiClient
    from .llm_bedrock import BedrockClient

    return BedrockClient


def llm_configuration_error(settings: Settings) -> str | None:
    return _provider(settings).configuration_error(settings)


def make_llm_client(settings: Settings, *, task: Task = "planning") -> LLMClient:
    """Create the configured generation client without opening a transport."""
    return _provider(settings)(settings, task=task)
