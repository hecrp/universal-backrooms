"""
Streaming Session

Wraps the backrooms SessionOrchestrator to provide streaming
capabilities for the dashboard WebSocket connections.
"""

import asyncio
import os
from pathlib import Path
from typing import Callable, Dict, Any, List
from datetime import datetime

from backrooms.core.config import ConfigurationManager
from backrooms.core.models import ModelResponse, ModelConfig, ConversationContext
from backrooms.providers.factory import ModelProviderFactory
from backrooms.providers.base import AbstractModelProvider
from backrooms.templates.loader import TemplateLoader
from backrooms.providers.retry_strategy import exponential_backoff
from utils.logger import StructuredLogger

from services.runner_service import ConversationConfig, ConversationState


class StreamingSession:
    """
    A conversation session that streams messages via callbacks.
    
    This is a simplified version of SessionOrchestrator optimized
    for async execution and real-time streaming.
    """
    
    def __init__(
        self,
        conversation_id: str,
        config: ConversationConfig,
        config_manager: ConfigurationManager,
        message_callback: Callable[[Dict[str, Any]], None],
        state: ConversationState
    ):
        """
        Initialize the streaming session.
        
        Args:
            conversation_id: Unique conversation identifier
            config: Conversation configuration
            config_manager: Configuration manager instance
            message_callback: Callback for message events
            state: Conversation state for control (pause/stop)
        """
        self.conversation_id = conversation_id
        self.config = config
        self.config_manager = config_manager
        self.callback = message_callback
        self.state = state
        
        self.turn = 0
        self.should_stop = False
        
        print(f"[SESSION] Initializing session for {conversation_id}")
        print(f"[SESSION] Models: {config.models}, Template: {config.template}")
        
        # Initialize providers and contexts
        try:
            self.providers = self._init_providers()
            print(f"[SESSION] Providers initialized: {list(self.providers.keys())}")
        except Exception as e:
            print(f"[SESSION] Failed to init providers: {e}")
            import traceback
            traceback.print_exc()
            raise
        
        try:
            self.contexts = self._load_template()
            print(f"[SESSION] Template loaded, {len(self.contexts)} contexts")
        except Exception as e:
            print(f"[SESSION] Failed to load template: {e}")
            import traceback
            traceback.print_exc()
            raise
        
        limits = self.config_manager.get_limits()
        self.max_retries = limits.get("max_retries", 3)
        self.retry_delay = limits.get("retry_delay", 1)
        
        # Initialize structured logger for persistence
        self.logger = self._init_logger()
    
    def _init_logger(self) -> StructuredLogger:
        """
        Initialize the structured logger for persisting conversations.
        
        Creates a logger that saves to BackroomsLogs/ with date-based organization.
        """
        from pathlib import Path
        
        # Get the project root (parent of backrooms-dashboard)
        project_root = Path(__file__).parent.parent.parent.parent
        logs_dir = project_root / "BackroomsLogs"
        
        # Create date-based subdirectory (YYYY/MM)
        now = datetime.now()
        date_dir = logs_dir / str(now.year) / f"{now.month:02d}"
        date_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate filename: model1_model2_template_timestamp.json
        models_str = "_".join(m.replace("/", "-") for m in self.config.models)
        template_str = self.config.template.replace("/", "_").replace("\\", "_")
        timestamp = now.strftime("%Y%m%d_%H%M%S")
        filename = f"{models_str}_{template_str}_{timestamp}.json"
        
        log_path = date_dir / filename
        
        logger = StructuredLogger(
            log_dir=str(logs_dir),
            session_id=self.conversation_id,
            models=self.config.models,
            template=self.config.template,
            language=self.config.language,
            verbose=False
        )
        logger.set_json_log_path(str(log_path))
        
        print(f"[SESSION] Logger initialized, will save to: {log_path}")
        
        return logger
    
    def _init_providers(self) -> Dict[str, AbstractModelProvider]:
        """Initialize required model providers."""
        providers = {}
        
        for model_key in self.config.models:
            company = self._get_provider_company(model_key)
            
            if company not in providers:
                provider = self._create_provider(model_key, company)
                providers[company] = provider
        
        return providers
    
    def _get_provider_company(self, model_key: str) -> str:
        """Get the provider company for a model."""
        if model_key.lower() == "cli":
            return "cli"
        model_config = self.config_manager.get_model_config(model_key)
        return model_config.company
    
    def _create_provider(self, model_key: str, company: str) -> AbstractModelProvider:
        """Create a provider instance for a model."""
        if company == "cli":
            cli_config = ModelConfig(
                api_name="cli",
                display_name="CLI",
                company="cli"
            )
            world_interface_config = self.config_manager.get_world_interface_config()
            credentials = self.config_manager.get_provider_credentials("cli")
            
            return ModelProviderFactory.create(
                "cli",
                cli_config,
                api_key=credentials.get("api_key", ""),
                url=world_interface_config.get("url"),
                timeout=world_interface_config.get("timeout", 30)
            )
        
        model_config = self.config_manager.get_model_config(model_key)
        credentials = self.config_manager.get_provider_credentials(company)
        
        if company == "ollama":
            ollama_config = self.config_manager.get_ollama_config()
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
        """Load template and create conversation contexts."""
        from pathlib import Path
        
        model_configs = []
        for model_key in self.config.models:
            if model_key.lower() == "cli":
                model_configs.append(ModelConfig(
                    api_name="cli",
                    display_name="CLI",
                    company="cli"
                ))
            else:
                model_configs.append(self.config_manager.get_model_config(model_key))
        
        # Use templates directory relative to project root (parent of backrooms-dashboard)
        project_root = Path(__file__).parent.parent.parent.parent
        templates_dir = project_root / "templates"
        
        template_loader = TemplateLoader(
            language=self.config.language,
            templates_dir=str(templates_dir)
        )
        contexts = template_loader.load(
            self.config.template,
            self.config.models,
            model_configs
        )
        
        return contexts
    
    def _get_provider_for_model(self, model_key: str) -> AbstractModelProvider:
        """Get the provider instance for a model."""
        if model_key.lower() == "cli":
            provider = self.providers.get("cli")
            if not provider:
                raise ValueError("CLI provider not initialized")
            return provider
        
        model_config = self.config_manager.get_model_config(model_key)
        provider = self.providers.get(model_config.company)
        if not provider:
            raise ValueError(f"Provider for {model_config.company} not initialized")
        
        return provider
    
    async def generate_response(self, context_index: int) -> ModelResponse:
        """
        Generate a response for a specific context with infinite retry logic.
        
        Will keep retrying until successful or manually stopped by the user.
        Uses exponential backoff with a max delay of 60 seconds.
        
        Args:
            context_index: Index of the context/actor
        
        Returns:
            ModelResponse with the generated response
        """
        context = self.contexts[context_index]
        model_key = context.model_key
        
        provider = self._get_provider_for_model(model_key)
        
        use_system_prompt = model_key.lower() != "cli"
        system_prompt = context.system_prompt if use_system_prompt else None
        
        attempt = 0
        last_error = None
        
        while True:
            # Check for stop signal before each attempt
            if self.state.stop_event.is_set():
                raise RuntimeError("Conversation stopped by user during retry")
            
            try:
                # Run synchronous provider call in thread pool
                response = await asyncio.get_event_loop().run_in_executor(
                    None,
                    lambda: provider.generate_response(
                        context.get_messages(),
                        system_prompt
                    )
                )
                
                # If we had previous errors, notify success
                if attempt > 0:
                    self.callback({
                        "type": "retry_success",
                        "actor": context.actor_name,
                        "model": model_key,
                        "attempts": attempt + 1,
                        "turn": self.turn
                    })
                    print(f"[SESSION] Retry succeeded after {attempt + 1} attempts")
                
                return response
            
            except Exception as e:
                attempt += 1
                last_error = e
                
                # Calculate wait time with exponential backoff (max 60 seconds)
                wait_time = exponential_backoff(
                    min(attempt - 1, 10),  # Cap backoff calculation at attempt 10
                    self.retry_delay,
                    max_delay=60.0,
                    jitter=True
                )
                
                # Emit retry event
                self.callback({
                    "type": "retrying",
                    "actor": context.actor_name,
                    "model": model_key,
                    "error": str(e),
                    "attempt": attempt,
                    "wait_seconds": round(wait_time, 1),
                    "turn": self.turn
                })
                
                print(f"[SESSION] Retry {attempt} for {context.actor_name} after error: {str(e)[:100]}. Waiting {wait_time:.1f}s...")
                
                # Wait with periodic checks for stop signal
                elapsed = 0
                check_interval = 0.5  # Check every 0.5 seconds
                while elapsed < wait_time:
                    if self.state.stop_event.is_set():
                        raise RuntimeError("Conversation stopped by user during retry wait")
                    
                    sleep_time = min(check_interval, wait_time - elapsed)
                    await asyncio.sleep(sleep_time)
                    elapsed += sleep_time
    
    async def run(self):
        """Execute the conversation loop."""
        run_error = None
        end_reason = "completed"
        
        # Emit session start event
        self.callback({
            "type": "session_start",
            "conversation_id": self.conversation_id,
            "models": self.config.models,
            "template": self.config.template,
            "max_turns": self.config.max_turns,
            "log_path": self.logger.json_log_path
        })
        
        # Log session start event
        self.logger.log_event("session_start", {
            "models": self.config.models,
            "template": self.config.template,
            "max_turns": self.config.max_turns,
            "language": self.config.language
        })
        
        try:
            while self.turn < self.config.max_turns and not self.should_stop:
                # Check for stop signal
                if self.state.stop_event.is_set():
                    self.should_stop = True
                    end_reason = "stopped"
                    break
                
                # Check for pause signal
                while not self.state.pause_event.is_set() and self.state.status == "paused":
                    await asyncio.sleep(0.5)
                    if self.state.stop_event.is_set():
                        self.should_stop = True
                        end_reason = "stopped"
                        break
                
                if self.should_stop:
                    break
                
                # Run one turn
                await self._run_turn()
                self.turn += 1
                self.state.current_turn = self.turn
            
            if self.turn >= self.config.max_turns and not self.should_stop:
                end_reason = "max_turns_reached"
                
        except Exception as e:
            run_error = e
            end_reason = "error"
            raise
        
        finally:
            # Always save the structured log
            try:
                self.logger.save_json_log()
                print(f"[SESSION] Log saved for conversation {self.conversation_id}")
            except Exception as e:
                print(f"[SESSION] Failed to save log: {e}")
            
            # Get final stats from logger
            stats = self.logger.get_stats()
            
            # Emit session end event
            self.callback({
                "type": "session_end",
                "conversation_id": self.conversation_id,
                "total_turns": self.turn,
                "reason": end_reason,
                "stats": stats,
                "log_path": self.logger.json_log_path,
                "error": str(run_error) if run_error else None
            })
    
    async def _run_turn(self):
        """Execute one complete turn of conversation."""
        for i, context in enumerate(self.contexts):
            # Check stop signal between responses
            if self.state.stop_event.is_set():
                self.should_stop = True
                return
            
            # Emit typing indicator
            self.callback({
                "type": "typing",
                "actor": context.actor_name,
                "model": context.model_key,
                "turn": self.turn
            })
            
            try:
                response = await self.generate_response(i)
                
                # Calculate cost if not provided
                cost = response.cost
                if cost is None and response.input_tokens and response.output_tokens:
                    model_config = self.config_manager.get_model_config(context.model_key)
                    cost = (
                        response.input_tokens * model_config.cost_per_input_token +
                        response.output_tokens * model_config.cost_per_output_token
                    )
                
                # Log turn to structured logger for persistence
                self.logger.log_turn(
                    turn=self.turn,
                    actor=context.actor_name,
                    model=context.model_key,
                    response=response.text,
                    tokens_used=response.tokens_used,
                    input_tokens=response.input_tokens,
                    output_tokens=response.output_tokens,
                    latency_ms=response.latency_ms,
                    cost=cost
                )
                
                # Emit message event
                self.callback({
                    "type": "message",
                    "actor": context.actor_name,
                    "model": context.model_key,
                    "content": response.text,
                    "turn": self.turn,
                    "tokens": response.tokens_used,
                    "input_tokens": response.input_tokens,
                    "output_tokens": response.output_tokens,
                    "latency_ms": response.latency_ms,
                    "cost": cost,
                    "timestamp": datetime.now().isoformat()
                })
                
                # Check for conversation end signal
                if "^C^C" in response.text:
                    self.should_stop = True
                    return
                
                # Update all contexts with the response
                for j, other_context in enumerate(self.contexts):
                    role = "assistant" if i == j else "user"
                    other_context.add_message(role, response.text)
                    
            except Exception as e:
                # Log error to structured logger
                self.logger.log_error(
                    error_type="generation_error",
                    error_msg=str(e),
                    details={
                        "actor": context.actor_name,
                        "model": context.model_key,
                        "turn": self.turn
                    }
                )
                
                self.callback({
                    "type": "error",
                    "actor": context.actor_name,
                    "model": context.model_key,
                    "error": str(e),
                    "turn": self.turn
                })
                self.should_stop = True
                raise
