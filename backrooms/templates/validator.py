"""
Template validation.

Validates template structure and content to provide clear error messages
when templates are malformed.
"""

from typing import Dict, Any, List, Optional
from pathlib import Path


class TemplateValidationError(Exception):
    """Raised when template validation fails."""
    
    def __init__(self, message: str, template_path: Optional[Path] = None):
        self.template_path = template_path
        if template_path:
            message = f"{message} (in {template_path})"
        super().__init__(message)


class TemplateValidator:
    """
    Validates template structure and content.
    
    Provides detailed error messages for common template issues.
    """
    
    def validate_raw_configs(
        self,
        configs: List[Dict[str, Any]],
        expected_actors: int,
        template_path: Optional[Path] = None
    ) -> None:
        """
        Validate raw configurations loaded from JSONL.
        
        Args:
            configs: List of actor configurations
            expected_actors: Expected number of actors (models)
            template_path: Path to template file for error messages
        
        Raises:
            TemplateValidationError: If validation fails
        """
        if not configs:
            raise TemplateValidationError(
                "Template is empty (no actor configurations)",
                template_path
            )
        
        if len(configs) != expected_actors:
            raise TemplateValidationError(
                f"Template requires {len(configs)} actors, "
                f"but {expected_actors} models provided",
                template_path
            )
        
        for i, config in enumerate(configs):
            self._validate_actor_config(config, i, template_path)
    
    def _validate_actor_config(
        self,
        config: Dict[str, Any],
        actor_index: int,
        template_path: Optional[Path]
    ) -> None:
        """
        Validate a single actor configuration.
        
        Args:
            config: Actor configuration dictionary
            actor_index: Index of this actor (for error messages)
            template_path: Template path for error messages
        """
        if not isinstance(config, dict):
            raise TemplateValidationError(
                f"Actor {actor_index} configuration must be a dictionary, "
                f"got {type(config).__name__}",
                template_path
            )
        
        # system_prompt is required
        if "system_prompt" not in config:
            raise TemplateValidationError(
                f"Actor {actor_index} missing required 'system_prompt' field",
                template_path
            )
        
        system_prompt = config["system_prompt"]
        if not isinstance(system_prompt, str):
            raise TemplateValidationError(
                f"Actor {actor_index} 'system_prompt' must be a string, "
                f"got {type(system_prompt).__name__}",
                template_path
            )
        
        # Validate context if present
        if "context" in config:
            self._validate_context(config["context"], actor_index, template_path)
    
    def _validate_context(
        self,
        context: Any,
        actor_index: int,
        template_path: Optional[Path]
    ) -> None:
        """
        Validate the context array for an actor.
        
        Args:
            context: Context value to validate
            actor_index: Index of the actor
            template_path: Template path for error messages
        """
        if not isinstance(context, list):
            raise TemplateValidationError(
                f"Actor {actor_index} 'context' must be a list, "
                f"got {type(context).__name__}",
                template_path
            )
        
        for msg_index, message in enumerate(context):
            if not isinstance(message, dict):
                raise TemplateValidationError(
                    f"Actor {actor_index}, context message {msg_index} "
                    f"must be a dictionary",
                    template_path
                )
            
            if "role" not in message:
                raise TemplateValidationError(
                    f"Actor {actor_index}, context message {msg_index} "
                    f"missing 'role' field",
                    template_path
                )
            
            role = message["role"]
            if role not in ("user", "assistant"):
                raise TemplateValidationError(
                    f"Actor {actor_index}, context message {msg_index} "
                    f"has invalid role '{role}' (must be 'user' or 'assistant')",
                    template_path
                )
            
            if "content" not in message:
                raise TemplateValidationError(
                    f"Actor {actor_index}, context message {msg_index} "
                    f"missing 'content' field",
                    template_path
                )
            
            content = message["content"]
            if not isinstance(content, str):
                raise TemplateValidationError(
                    f"Actor {actor_index}, context message {msg_index} "
                    f"'content' must be a string",
                    template_path
                )
    
    def validate_model_keys(
        self,
        model_keys: List[str],
        min_actors: int = 1
    ) -> None:
        """
        Validate model keys list.
        
        Args:
            model_keys: List of model identifiers
            min_actors: Minimum required number of models
        
        Raises:
            TemplateValidationError: If validation fails
        """
        if not model_keys:
            raise TemplateValidationError(
                "No model keys provided"
            )
        
        if len(model_keys) < min_actors:
            raise TemplateValidationError(
                f"At least {min_actors} model(s) required, "
                f"got {len(model_keys)}"
            )
        
        for i, key in enumerate(model_keys):
            if not isinstance(key, str):
                raise TemplateValidationError(
                    f"Model key {i} must be a string, "
                    f"got {type(key).__name__}"
                )
            
            if not key.strip():
                raise TemplateValidationError(
                    f"Model key {i} is empty"
                )
