"""
Domain-specific exceptions for the backrooms engine.

Provides structured error handling with clear, contextual error messages
for different failure modes throughout the application.
"""

from typing import Optional, Dict, Any


class BackroomsError(Exception):
    """
    Base exception for all backrooms errors.
    
    Provides consistent error formatting and optional context data.
    """
    
    def __init__(
        self,
        message: str,
        context: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize the error.
        
        Args:
            message: Human-readable error message
            context: Optional dictionary with additional error context
        """
        self.message = message
        self.context = context or {}
        super().__init__(self._format_message())
    
    def _format_message(self) -> str:
        """Format the error message with context if available."""
        if self.context:
            context_str = ", ".join(f"{k}={v}" for k, v in self.context.items())
            return f"{self.message} ({context_str})"
        return self.message


# Configuration Errors

class ConfigurationError(BackroomsError):
    """Raised when configuration is invalid or missing."""
    pass


class ModelNotFoundError(ConfigurationError):
    """Raised when a requested model is not found in configuration."""
    
    def __init__(self, model_key: str, available_models: Optional[list] = None):
        context = {"model": model_key}
        if available_models:
            context["available"] = ", ".join(available_models[:5])
            if len(available_models) > 5:
                context["available"] += "..."
        
        super().__init__(
            f"Model '{model_key}' not found in configuration",
            context
        )
        self.model_key = model_key
        self.available_models = available_models


class MissingCredentialsError(ConfigurationError):
    """Raised when required API credentials are not available."""
    
    def __init__(self, provider: str, env_var: str):
        super().__init__(
            f"API credentials for {provider} not found",
            {"env_var": env_var}
        )
        self.provider = provider
        self.env_var = env_var


# Template Errors

class TemplateError(BackroomsError):
    """Base class for template-related errors."""
    pass


class TemplateNotFoundError(TemplateError):
    """Raised when a requested template does not exist."""
    
    def __init__(
        self,
        template_name: str,
        language: str = "en",
        available_templates: Optional[list] = None
    ):
        context = {"template": template_name, "language": language}
        if available_templates:
            context["similar"] = ", ".join(available_templates[:3])
        
        super().__init__(
            f"Template '{template_name}' not found",
            context
        )
        self.template_name = template_name
        self.language = language


class TemplateValidationError(TemplateError):
    """Raised when a template fails validation."""
    
    def __init__(
        self,
        message: str,
        template_path: Optional[str] = None,
        line_number: Optional[int] = None
    ):
        context = {}
        if template_path:
            context["file"] = template_path
        if line_number:
            context["line"] = line_number
        
        super().__init__(message, context)
        self.template_path = template_path
        self.line_number = line_number


class TemplateCompilationError(TemplateError):
    """Raised when template compilation from JSON to JSONL fails."""
    
    def __init__(self, source_path: str, reason: str):
        super().__init__(
            f"Failed to compile template: {reason}",
            {"source": source_path}
        )
        self.source_path = source_path
        self.reason = reason


# Provider Errors

class ProviderError(BackroomsError):
    """Base class for provider-related errors."""
    pass


class ProviderNotFoundError(ProviderError):
    """Raised when a requested provider is not registered."""
    
    def __init__(self, provider_name: str, available_providers: Optional[list] = None):
        context = {"provider": provider_name}
        if available_providers:
            context["available"] = ", ".join(available_providers)
        
        super().__init__(
            f"Provider '{provider_name}' not found",
            context
        )
        self.provider_name = provider_name


class ProviderInitializationError(ProviderError):
    """Raised when a provider fails to initialize."""
    
    def __init__(self, provider_name: str, reason: str):
        super().__init__(
            f"Failed to initialize provider '{provider_name}': {reason}",
            {"provider": provider_name}
        )
        self.provider_name = provider_name
        self.reason = reason


class APIError(ProviderError):
    """Raised when an API call fails."""
    
    def __init__(
        self,
        provider: str,
        message: str,
        status_code: Optional[int] = None,
        retry_after: Optional[int] = None
    ):
        context = {"provider": provider}
        if status_code:
            context["status"] = status_code
        if retry_after:
            context["retry_after"] = retry_after
        
        super().__init__(message, context)
        self.provider = provider
        self.status_code = status_code
        self.retry_after = retry_after


class RateLimitError(APIError):
    """Raised when rate limit is exceeded."""
    
    def __init__(
        self,
        provider: str,
        retry_after: Optional[int] = None
    ):
        super().__init__(
            provider,
            f"Rate limit exceeded for {provider}",
            status_code=429,
            retry_after=retry_after
        )


# Session Errors

class SessionError(BackroomsError):
    """Base class for session-related errors."""
    pass


class MaxRetriesExceededError(SessionError):
    """Raised when maximum retries have been exhausted."""
    
    def __init__(self, operation: str, max_retries: int, last_error: Optional[str] = None):
        context = {"operation": operation, "max_retries": max_retries}
        if last_error:
            context["last_error"] = last_error
        
        super().__init__(
            f"Maximum retries ({max_retries}) exceeded for {operation}",
            context
        )
        self.operation = operation
        self.max_retries = max_retries
        self.last_error = last_error


class ConversationStoppedError(SessionError):
    """Raised when a conversation is stopped externally."""
    
    def __init__(self, reason: str = "User requested stop"):
        super().__init__(f"Conversation stopped: {reason}")
        self.reason = reason


# Batch Errors

class BatchError(BackroomsError):
    """Base class for batch execution errors."""
    pass


class BatchConfigurationError(BatchError):
    """Raised when batch configuration is invalid."""
    
    def __init__(self, message: str, config_path: Optional[str] = None):
        context = {}
        if config_path:
            context["config_file"] = config_path
        
        super().__init__(message, context)
        self.config_path = config_path


class BatchExecutionError(BatchError):
    """Raised when batch execution fails."""
    
    def __init__(
        self,
        message: str,
        successful: int = 0,
        failed: int = 0
    ):
        super().__init__(
            message,
            {"successful": successful, "failed": failed}
        )
        self.successful = successful
        self.failed = failed


class IncompatibleModelsError(BatchError):
    """Raised when batch requires specific model types that aren't met."""
    
    def __init__(self, required_provider: str, incompatible_models: list):
        super().__init__(
            f"Batch requires all {required_provider} models",
            {"incompatible": ", ".join(incompatible_models)}
        )
        self.required_provider = required_provider
        self.incompatible_models = incompatible_models
