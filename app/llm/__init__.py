"""Select the configured structured classification provider.

Construction is deferred until requested. Importing the adapters initializes
shared process limits without making a model request.
"""

from app.core.config import settings
from app.llm.base import LLMProvider
from app.llm.providers import ClaudeProvider
from app.llm.providers import FakeProvider
from app.llm.providers import GeminiProvider
from app.llm.providers import OllamaProvider


def get_provider() -> LLMProvider:
    """Construct the selected adapter without falling back to another service.

    Returns:
        A fresh provider using the shared process limits.

    Raises:
        NotConfigured: Required provider settings are missing or invalid.
        KeyError: The configured provider has no registered adapter.
    """
    return {
        "fake": FakeProvider,
        "gemini": GeminiProvider,
        "ollama": OllamaProvider,
        "claude": ClaudeProvider,
    }[settings.LLM_PROVIDER]()
