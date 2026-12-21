"""Select the text provider for application and development callers."""

from .config import Settings
from .llm_client import LLMClient
from .llm_gemini import GeminiClient


def llm_configuration_error(settings: Settings) -> str | None:
    return GeminiClient.configuration_error(settings)


def make_llm_client(settings: Settings) -> LLMClient:
    """Create the configured generation client without opening a transport."""
    return GeminiClient(settings)
