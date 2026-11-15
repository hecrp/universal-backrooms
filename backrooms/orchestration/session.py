"""
Session orchestrator - manages conversation state and turn execution.

Coordinates model providers, context management, and response generation
for multi-turn conversations between AI models.
"""

import time
from typing import List, Dict, Optional, Any

from backrooms.core.models import ModelResponse, ModelConfig, ConversationContext
from backrooms.core.config import ConfigurationManager
from backrooms.providers.factory import ModelProviderFactory
from backrooms.providers.base import AbstractModelProvider
from backrooms.templates.loader import TemplateLoader
from backrooms.templates.aesthetics import AestheticOverrides
from backrooms.rendering.base import AbstractRenderer
from backrooms.providers.retry_strategy import exponential_backoff
from utils.logger import StructuredLogger


class SessionOrchestrator:
    """
    Orchestrates a conversation session between multiple models.
    
    Responsibilities:
    - Initialize model providers
    - Load templates and create conversation contexts
    - Coordinate response generation
    - Manage conversation flow
    - Delegate rendering and logging to specialized components
    """
    
    def __init__(
        self,
        models: List[str],
        template: str,
        config_manager: ConfigurationManager,
        renderer: AbstractRenderer,
        logger: StructuredLogger,
        language: str = "en",
        seed: Optional[int] = None,
        aesthetic_overrides: Optional[AestheticOverrides] = None,
    ):
        """
        Initialize the session orchestrator.
        
        Args:
            models: List of model identifiers
            template: Template name to use
            config_manager: Configuration manager instance
            renderer: Renderer for output
            logger: Structured logger instance
            language: Template language code
            seed: Optional aesthetic seed for reproducible material draws
            aesthetic_overrides: Optional palette/charset/composition locks
        """
        self.models = models
        self.template = template
        self.config = config_manager
        self.renderer = renderer
        self.logger = logger
        self.language = language
        self.seed = seed
        self.aesthetic_overrides = aesthetic_overrides
        self.aesthetics_meta: Optional[Dict[str, Any]] = None
        
        self.turn = 0
        self.should_stop = False
        
        self.config.validate_models(models)
        self.providers = self._init_providers()
        self.contexts = self._load_template()
        
        limits = self.config.get_limits()
        self.max_retries = limits.get("max_retries", 3)
        self.retry_delay = limits.get("retry_delay", 1)
    
    def _init_providers(self) -> Dict[str, AbstractModelProvider]:
        """
        Initialize required model providers.
        
        Returns:
            Dictionary of initialized providers keyed by company name
        """
        providers = {}
        
        for model_key in self.models:
            company = self._get_provider_company(model_key)
            
            if company not in providers:
                try:
                    provider = self._create_provider(model_key, company)
                    providers[company] = provider
                    self.logger.logger.info(f"Initialized provider: {company}")
                except Exception as e:
                    self.logger.log_error(
                        "ProviderInitError",
                        f"Failed to initialize {company}: {e}"
                    )
                    raise
        
        return providers
    
    def _get_provider_company(self, model_key: str) -> str:
        """Get the provider company for a model."""
        if model_key.lower() == "cli":
            return "cli"
        model_config = self.config.get_model_config(model_key)
        return model_config.company
    
    def _create_provider(self, model_key: str, company: str) -> AbstractModelProvider:
        """Create a provider instance for a model."""
        if company == "cli":
            cli_config = ModelConfig(
                api_name="cli",
                display_name="CLI",
                company="cli"
            )
            world_interface_config = self.config.get_world_interface_config()
            credentials = self.config.get_provider_credentials("cli")
            
            return ModelProviderFactory.create(
                "cli",
                cli_config,
                api_key=credentials.get("api_key", ""),
                url=world_interface_config.get("url"),
                timeout=world_interface_config.get("timeout", 30)
            )
        
        model_config = self.config.get_model_config(model_key)
        credentials = self.config.get_provider_credentials(company)
        
        if company == "ollama":
            ollama_config = self.config.get_ollama_config()
            return ModelProviderFactory.create(
                company,
                model_config,
                endpoint=ollama_config.get("endpoint"),
                timeout=ollama_config.get("timeout", 60)
            )
        
        provider_kwargs = credentials.copy()
        if company == "anthropic":
            provider_kwargs["enable_caching"] = True
        
        return ModelProviderFactory.create(
            company,
            model_config,
            **provider_kwargs
        )
    
    def _load_template(self) -> List[ConversationContext]:
        """
        Load template and create conversation contexts.
        
        Returns:
            List of conversation contexts, one per actor
        """
        model_configs = []
        for model_key in self.models:
            if model_key.lower() == "cli":
                model_configs.append(ModelConfig(
                    api_name="cli",
                    display_name="CLI",
                    company="cli"
                ))
            else:
                model_configs.append(self.config.get_model_config(model_key))
        
        template_loader = TemplateLoader(language=self.language)
        contexts, aesthetics_meta = template_loader.load_with_aesthetics(
            self.template,
            self.models,
            model_configs,
            seed=self.seed,
            aesthetic_overrides=self.aesthetic_overrides,
        )
        self.aesthetics_meta = aesthetics_meta
        
        self.logger.logger.info(
            f"Loaded template '{self.template}' with {len(contexts)} actors"
        )
        if aesthetics_meta:
            self.logger.logger.info(
                f"Aesthetics seed={aesthetics_meta.get('seed')} "
                f"scope={aesthetics_meta.get('scope')}"
            )
        
        return contexts
    
    def _get_provider_for_model(self, model_key: str) -> AbstractModelProvider:
        """Get the provider instance for a model."""
        if model_key.lower() == "cli":
            provider = self.providers.get("cli")
            if not provider:
                raise ValueError("CLI provider not initialized")
            return provider
        
        model_config = self.config.get_model_config(model_key)
        provider = self.providers.get(model_config.company)
        if not provider:
            raise ValueError(f"Provider for {model_config.company} not initialized")
        
        return provider
    
    def generate_response(self, context_index: int) -> ModelResponse:
        """
        Generate a response for a specific context with retry logic.
        
        Args:
            context_index: Index of the context/actor
        
        Returns:
            ModelResponse with the generated response
        
        Raises:
            Exception: If all retries fail
        """
        context = self.contexts[context_index]
        model_key = context.model_key
        
        provider = self._get_provider_for_model(model_key)
        
        use_system_prompt = model_key.lower() != "cli"
        system_prompt = context.system_prompt if use_system_prompt else None
        
        for attempt in range(self.max_retries):
            try:
                response = provider.generate_response(
                    context.get_messages(),
                    system_prompt
                )
                return response
            
            except Exception as e:
                error_type = type(e).__name__
                self.logger.log_error(
                    error_type,
                    str(e),
                    {"attempt": attempt + 1, "actor": context.actor_name}
                )
                
                if attempt == self.max_retries - 1:
                    raise
                
                wait_time = exponential_backoff(
                    attempt,
                    self.retry_delay,
                    max_delay=60.0,
                    jitter=True
                )
                self.logger.logger.warning(f"Retrying in {wait_time:.1f}s")
                time.sleep(wait_time)
        
        raise RuntimeError("Max retries exceeded")
    
    def run_turn(self) -> None:
        """
        Execute one complete turn of conversation.
        
        A turn consists of each actor generating a response in sequence.
        """
        for i, context in enumerate(self.contexts):
            response = self.generate_response(i)
            
            self.renderer.render_response(
                context.actor_name,
                response,
                self.turn,
                self.template
            )
            
            self.logger.log_turn(
                turn=self.turn,
                actor=context.actor_name,
                model=context.model_key,
                response=response.text,
                tokens_used=response.tokens_used,
                input_tokens=response.input_tokens,
                output_tokens=response.output_tokens,
                latency_ms=response.latency_ms
            )
            
            if "^C^C" in response.text:
                self.logger.logger.info(
                    f"{context.actor_name} ended conversation with ^C^C"
                )
                self.should_stop = True
                break
            
            for j, other_context in enumerate(self.contexts):
                role = "assistant" if i == j else "user"
                other_context.add_message(role, response.text)
    
    def add_intervention(self, message: str) -> None:
        """
        Add a human intervention to all contexts.
        
        Args:
            message: Intervention message
        """
        for context in self.contexts:
            context.add_message("user", message)
        
        self.logger.log_intervention("user", message)
        self.renderer.render_intervention("user", message)
