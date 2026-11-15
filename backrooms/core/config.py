"""
Configuration management for the backrooms engine.

Provides centralized loading, validation, and access to all system configuration
including model definitions, API credentials, and runtime limits.
"""

import json
import os
from typing import Dict, Optional, Any, List
from pathlib import Path

from backrooms.core.models import ModelConfig

# Environment variable names for API keys
ENV_VAR_ANTHROPIC = "ANTHROPIC_API_KEY"
ENV_VAR_OPENAI = "OPENAI_API_KEY"
ENV_VAR_WORLD_INTERFACE = "WORLD_INTERFACE_KEY"

# Provider to environment variable mapping
PROVIDER_ENV_VARS = {
    "anthropic": ENV_VAR_ANTHROPIC,
    "openai": ENV_VAR_OPENAI,
    "cli": ENV_VAR_WORLD_INTERFACE,
}


class ConfigurationManager:
    """
    Centralized configuration manager.
    
    Handles loading configuration from JSON files, merging with defaults,
    and providing typed access to model configurations and credentials.
    """
    
    DEFAULT_CONFIG = {
        "models": {
            "sonnet": {
                "api_name": "claude-3-5-sonnet-20240620",
                "display_name": "Claude",
                "company": "anthropic",
                "temperature": 1.0,
                "max_tokens": 1024,
                "cost_per_input_token": 0.000003,
                "cost_per_output_token": 0.000015
            },
            "opus": {
                "api_name": "claude-3-opus-20240229",
                "display_name": "Claude",
                "company": "anthropic",
                "temperature": 1.0,
                "max_tokens": 1024,
                "cost_per_input_token": 0.000015,
                "cost_per_output_token": 0.000075
            }
        },
        "limits": {
            "max_cost_per_session": 10.0,
            "max_retries": 3,
            "retry_delay": 1
        },
        "ollama": {
            "endpoint": "http://localhost:11434/api/chat",
            "generate_endpoint": "http://localhost:11434/api/generate",
            "timeout": 60,
            "analysis_model": "llama3.2"
        },
        "world_interface": {
            "url": "http://localhost:3000/v1/chat/completions",
            "timeout": 30
        },
        "logging": {
            "level": "INFO",
            "format": "json",
            "console_output": True
        }
    }
    
    def __init__(self, config_path: str = "config.json"):
        """
        Initialize the configuration manager.
        
        Args:
            config_path: Path to the JSON configuration file
        """
        self.config_path = config_path
        self.config = self._load_config()
        self._merge_ollama_models()
    
    def _load_config(self) -> Dict[str, Any]:
        """Load configuration from file or use defaults."""
        if not Path(self.config_path).exists():
            print(f"[WARN] Config file {self.config_path} not found, using defaults")
            return self.DEFAULT_CONFIG.copy()
        
        try:
            with open(self.config_path, 'r', encoding='utf-8') as f:
                config = json.load(f)
                return self._deep_merge(self.DEFAULT_CONFIG.copy(), config)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in config file {self.config_path}: {e}")
        except Exception as e:
            raise ValueError(f"Error loading config file {self.config_path}: {e}")
    
    def _deep_merge(self, base: Dict, override: Dict) -> Dict:
        """Deep merge two dictionaries."""
        result = base.copy()
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        return result
    
    def _merge_ollama_models(self) -> None:
        """Merge ollama_models into the main models dictionary."""
        if 'ollama_models' in self.config:
            if 'models' not in self.config:
                self.config['models'] = {}
            self.config['models'].update(self.config['ollama_models'])
    
    def get_model_config(self, model_key: str) -> ModelConfig:
        """
        Get configuration for a specific model.
        
        Args:
            model_key: Model identifier (e.g., "opus", "gpt4o")
        
        Returns:
            ModelConfig with the model's configuration
        
        Raises:
            ValueError: If the model is not found
        """
        models = self.config.get("models", {})
        if model_key not in models:
            raise ValueError(
                f"Model '{model_key}' not found. "
                f"Available: {', '.join(models.keys())}"
            )
        
        model_data = models[model_key]
        return ModelConfig(
            api_name=model_data["api_name"],
            display_name=model_data["display_name"],
            company=model_data["company"],
            temperature=model_data.get("temperature", 1.0),
            max_tokens=model_data.get("max_tokens", 1024),
            cost_per_input_token=model_data.get("cost_per_input_token", 0.0),
            cost_per_output_token=model_data.get("cost_per_output_token", 0.0),
            metadata=model_data.get("metadata", {})
        )
    
    def get_provider_credentials(self, provider: str) -> Dict[str, str]:
        """
        Get API credentials for a provider from environment variables.
        
        Args:
            provider: Provider name ("anthropic", "openai", etc.)
        
        Returns:
            Dictionary with credentials
        
        Raises:
            ValueError: If required credentials are not found
        """
        if provider == "ollama":
            return {}
        
        env_var = PROVIDER_ENV_VARS.get(provider)
        if not env_var:
            return {}
        
        api_key = os.getenv(env_var)
        if not api_key:
            raise ValueError(
                f"API key for {provider} not found. "
                f"Set {env_var} in your environment or .env file"
            )
        
        return {"api_key": api_key}
    
    def get_limits(self) -> Dict[str, Any]:
        """Get session limits configuration."""
        return self.config.get("limits", {})
    
    def get_ollama_config(self) -> Dict[str, Any]:
        """Get Ollama configuration."""
        return self.config.get("ollama", {})
    
    def get_world_interface_config(self) -> Dict[str, Any]:
        """Get World Interface (CLI provider) configuration."""
        return self.config.get("world_interface", {})
    
    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration."""
        return self.config.get("logging", {})
    
    def list_available_models(self) -> List[str]:
        """List all available model identifiers."""
        return list(self.config.get("models", {}).keys())
    
    def validate_models(self, model_keys: List[str]) -> bool:
        """
        Validate that all specified models exist.
        
        Args:
            model_keys: List of model identifiers to validate
        
        Returns:
            True if all models are valid
        
        Raises:
            ValueError: If any model is not found
        """
        available = set(self.list_available_models())
        available.add("cli")
        
        for model_key in model_keys:
            if model_key not in available:
                raise ValueError(
                    f"Invalid model '{model_key}'. "
                    f"Available: {', '.join(sorted(available))}"
                )
        
        return True
