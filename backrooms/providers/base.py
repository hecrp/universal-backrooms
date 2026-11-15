"""
Abstract provider interface for language models.

Defines the contract for all provider implementations. New providers
can be added without modifying existing code (Open/Closed Principle).
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional

from backrooms.core.models import ModelResponse, ModelConfig


class AbstractModelProvider(ABC):
    """
    Abstract base class for AI model providers.
    
    All providers must implement this interface to ensure compatibility
    and allow transparent switching between providers.
    """
    
    def __init__(self, config: ModelConfig, **kwargs):
        """
        Initialize the provider with configuration.
        
        Args:
            config: Immutable model configuration
            **kwargs: Additional provider-specific arguments
        """
        self.config = config
        self.kwargs = kwargs
    
    @abstractmethod
    def generate_response(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None
    ) -> ModelResponse:
        """
        Generate a response from the model.
        
        Args:
            messages: Conversation history
            system_prompt: System prompt (optional)
        
        Returns:
            ModelResponse with response text and metadata
        
        Raises:
            Exception: If generation fails
        """
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """
        Check if the provider is available and properly configured.
        
        Returns:
            True if the provider can generate responses
        """
        pass
    
    @property
    @abstractmethod
    def provider_name(self) -> str:
        """
        Unique provider identifier.
        
        Returns:
            Provider name (e.g., "anthropic", "openai")
        """
        pass
    
    def __repr__(self) -> str:
        return f"{self.__class__.__name__}({self.config.api_name})"
