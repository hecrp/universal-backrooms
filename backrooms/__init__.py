"""
Backrooms - Autonomous AI conversation engine.

A modular system for generating multi-turn conversations between AI models
with clean architecture and separation of concerns.
"""

from backrooms.core.models import ModelResponse, ModelConfig, ConversationContext
from backrooms.orchestration.runner import ConversationRunner
from backrooms.exceptions import (
    BackroomsError,
    ConfigurationError,
    ModelNotFoundError,
    MissingCredentialsError,
    TemplateError,
    TemplateNotFoundError,
    TemplateValidationError,
    ProviderError,
    APIError,
    RateLimitError,
    SessionError,
    BatchError,
)

__version__ = "3.1.0"
__all__ = [
    # Core models
    "ModelResponse",
    "ModelConfig", 
    "ConversationContext",
    "ConversationRunner",
    # Exceptions
    "BackroomsError",
    "ConfigurationError",
    "ModelNotFoundError",
    "MissingCredentialsError",
    "TemplateError",
    "TemplateNotFoundError",
    "TemplateValidationError",
    "ProviderError",
    "APIError",
    "RateLimitError",
    "SessionError",
    "BatchError",
]
