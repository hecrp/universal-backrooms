"""
AI model providers - Extensible provider architecture.

Lazy imports to avoid circular dependencies and optional dependencies.
"""

__all__ = [
    "AbstractModelProvider",
    "AnthropicProvider",
    "OpenAIProvider",
    "OllamaProvider",
    "CLIProvider",
    "ModelProviderFactory"
]


def __getattr__(name):
    """Lazy import of providers."""
    if name == "AbstractModelProvider":
        from backrooms.providers.base import AbstractModelProvider
        return AbstractModelProvider
    elif name == "AnthropicProvider":
        from backrooms.providers.anthropic_provider import AnthropicProvider
        return AnthropicProvider
    elif name == "OpenAIProvider":
        from backrooms.providers.openai_provider import OpenAIProvider
        return OpenAIProvider
    elif name == "OllamaProvider":
        from backrooms.providers.ollama_provider import OllamaProvider
        return OllamaProvider
    elif name == "CLIProvider":
        from backrooms.providers.cli_provider import CLIProvider
        return CLIProvider
    elif name == "ModelProviderFactory":
        from backrooms.providers.factory import ModelProviderFactory
        return ModelProviderFactory
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
