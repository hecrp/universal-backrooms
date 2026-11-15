"""
Model provider factory.

Creates provider instances using the factory pattern. Supports dynamic
registration of new providers without modifying existing code.
"""

from typing import Dict, Type, Any

from backrooms.core.models import ModelConfig
from backrooms.providers.base import AbstractModelProvider

# Lazy imports to avoid optional dependencies at import time
_PROVIDER_MODULES = {
    "anthropic": "backrooms.providers.anthropic_provider.AnthropicProvider",
    "anthropic_batch": "backrooms.providers.anthropic_batch_provider.AnthropicBatchProvider",
    "openai": "backrooms.providers.openai_provider.OpenAIProvider",
    "ollama": "backrooms.providers.ollama_provider.OllamaProvider",
    "cli": "backrooms.providers.cli_provider.CLIProvider"
}


class ModelProviderFactory:
    """
    Factory for creating model provider instances.
    
    Supports dynamic provider registration, allowing system extension
    without modifying factory code (Open/Closed Principle).
    
    Uses lazy loading to load providers only when needed, avoiding
    unnecessary dependencies.
    """
    
    # Registry of available providers (loaded lazily)
    _providers: Dict[str, Type[AbstractModelProvider]] = {}
    
    @classmethod
    def _ensure_provider_loaded(cls, provider_name: str):
        """Load a provider lazily if not already loaded."""
        if provider_name in cls._providers:
            return
        
        if provider_name not in _PROVIDER_MODULES:
            return
        
        # Dynamic import
        module_path = _PROVIDER_MODULES[provider_name]
        module_name, class_name = module_path.rsplit(".", 1)
        
        import importlib
        module = importlib.import_module(module_name)
        provider_class = getattr(module, class_name)
        
        cls._providers[provider_name] = provider_class
    
    @classmethod
    def create(
        cls,
        provider_name: str,
        config: ModelConfig,
        **kwargs: Any
    ) -> AbstractModelProvider:
        """
        Create a provider instance.
        
        Args:
            provider_name: Provider identifier ("anthropic", "openai", etc.)
            config: Model configuration
            **kwargs: Provider-specific arguments (api_key, endpoint, timeout)
        
        Returns:
            Instantiated provider
        
        Raises:
            ValueError: If provider does not exist
        
        Example:
            >>> config = ModelConfig(...)
            >>> provider = ModelProviderFactory.create(
            ...     "anthropic",
            ...     config,
            ...     api_key="sk-..."
            ... )
        """
        # Load provider lazily
        cls._ensure_provider_loaded(provider_name)
        
        provider_class = cls._providers.get(provider_name)
        
        if not provider_class:
            available = ", ".join(_PROVIDER_MODULES.keys())
            raise ValueError(
                f"Unknown provider: '{provider_name}'. "
                f"Available providers: {available}"
            )
        
        return provider_class(config, **kwargs)
    
    @classmethod
    def register_provider(
        cls,
        name: str,
        provider_class: Type[AbstractModelProvider]
    ):
        """
        Register a new provider.
        
        Allows extending the system with new providers without modifying
        factory code (Open/Closed Principle).
        
        Args:
            name: Provider identifier
            provider_class: Class implementing AbstractModelProvider
        
        Example:
            >>> class GeminiProvider(AbstractModelProvider):
            ...     pass
            >>> 
            >>> ModelProviderFactory.register_provider("gemini", GeminiProvider)
        """
        if not issubclass(provider_class, AbstractModelProvider):
            raise TypeError(
                f"{provider_class.__name__} must inherit from AbstractModelProvider"
            )
        
        cls._providers[name] = provider_class
    
    @classmethod
    def list_providers(cls) -> list:
        """
        List all registered providers.
        
        Returns:
            List of available provider names
        """
        return list(_PROVIDER_MODULES.keys())
    
    @classmethod
    def is_provider_registered(cls, name: str) -> bool:
        """
        Check if a provider is registered.
        
        Args:
            name: Provider name
        
        Returns:
            True if the provider exists
        """
        return name in _PROVIDER_MODULES or name in cls._providers
