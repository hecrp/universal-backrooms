"""
Anthropic Batch API executor for batch execution.

Executes conversations using Anthropic's Batch API for 50% cost reduction.
Requires all conversations to use Anthropic models only.
"""

import os
import time
import datetime
from typing import Dict, List, Any, Optional

from backrooms.orchestration.batch_executor_base import BatchExecutorBase, LoggingMixin
from backrooms.orchestration.batch_config import BatchConfig, ConversationConfig
from backrooms.orchestration.batch_state import BatchStateManager
from backrooms.core.config import ConfigurationManager
from backrooms.templates.loader import TemplateLoader
from backrooms.providers.anthropic_params import extract_assistant_text


class AnthropicBatchExecutor(BatchExecutorBase, LoggingMixin):
    """
    Executes batch conversations using Anthropic Batch API.
    
    Features:
    - 50% cost reduction
    - Async processing (may take minutes)
    - All models must be Anthropic
    
    Strategy: Batch by turn and actor
    - Turn 0, Actor 0 -> batch all conversations
    - Wait for results
    - Turn 0, Actor 1 -> batch all conversations
    - Continue until max turns
    """
    
    def __init__(
        self,
        config: BatchConfig,
        config_manager: ConfigurationManager,
        verbose: bool = False,
        quiet: bool = False
    ):
        """
        Initialize the Anthropic batch executor.
        
        Args:
            config: Batch configuration
            config_manager: Model configuration manager
            verbose: Enable verbose output
            quiet: Minimal output mode
        """
        super().__init__(config, config_manager, verbose, quiet)
        self.state_manager = BatchStateManager(config.output_directory)
        self.template_loader = TemplateLoader()
    
    def supports_batch(self, conversations: List[ConversationConfig]) -> bool:
        """
        Check if all conversations use only Anthropic models.
        
        Args:
            conversations: List of conversation configurations
        
        Returns:
            True if all models are Anthropic
        """
        for conv_config in conversations:
            for model_key in conv_config.models:
                try:
                    model_config = self.config_manager.get_model_config(model_key)
                    if model_config.company != "anthropic":
                        return False
                except Exception:
                    return False
        return True
    
    def execute(self) -> None:
        """Execute all conversations using Anthropic Batch API."""
        from backrooms.providers.anthropic_batch_provider import AnthropicBatchProvider
        
        self._log("INFO", "-" * 60)
        start_time = time.time()
        
        # Get API key
        credentials = self.config_manager.get_provider_credentials("anthropic")
        api_key = credentials.get("api_key") or os.getenv("ANTHROPIC_API_KEY")
        
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY not found")
        
        # Initialize conversation states
        self._log("INFO", "Initializing conversations and loggers")
        self._initialize_all_states()
        
        # Calculate execution bounds
        max_turns = max(conv.max_turns for conv in self.config.conversations)
        num_actors = len(self.config.conversations[0].models)
        
        # Execute turn by turn, actor by actor
        for turn in range(max_turns):
            for actor_idx in range(num_actors):
                self._execute_turn_actor_batch(
                    turn,
                    actor_idx,
                    api_key
                )
        
        # Save all logs
        self._log("INFO", "Saving JSON logs")
        self.state_manager.save_all_logs()
        
        # Collect results
        total_duration = time.time() - start_time
        self.results = self.state_manager.get_all_results(total_duration)
        
        if self.verbose:
            for conv_id, result in self.results.items():
                self._log("INFO", f"    {conv_id}: {result['json_log_path']}")
    
    def _initialize_all_states(self) -> None:
        """Initialize state for all conversations."""
        for conv_config in self.config.conversations:
            template_path = self.template_loader.get_template_path(
                conv_config.template,
                conv_config.language
            )
            template_data = self.template_loader._load_jsonl(template_path)
            model_configs = [
                self.config_manager.get_model_config(model_key)
                for model_key in conv_config.models
            ]
            locks = conv_config.aesthetic_locks()
            from backrooms.templates.aesthetics import AestheticOverrides
            contexts, aesthetics_meta = self.template_loader.create_contexts_from_raw(
                template_data,
                conv_config.models,
                model_configs,
                seed=locks["seed"],
                aesthetic_overrides=AestheticOverrides(
                    seed=locks["seed"],
                    palette=locks["palette"],
                    charset=locks["charset"],
                    composition=locks["composition"],
                ),
                language=conv_config.language,
            )
            
            state = self.state_manager.initialize_state(conv_config, contexts)
            if aesthetics_meta:
                state.logger.log_event("aesthetics", aesthetics_meta)
                state.logger.log_data["metadata"]["aesthetics"] = aesthetics_meta
    
    def _execute_turn_actor_batch(
        self,
        turn: int,
        actor_idx: int,
        api_key: str
    ) -> None:
        """
        Execute a batch for one turn/actor combination.
        
        Args:
            turn: Turn number
            actor_idx: Actor index
            api_key: Anthropic API key
        """
        from backrooms.providers.anthropic_batch_provider import AnthropicBatchProvider
        
        # Find active conversations for this turn
        active_convs = []
        for conv_config in self.config.conversations:
            if turn < conv_config.max_turns:
                active_convs.append(conv_config)
        
        if not active_convs:
            return
        
        # Get model config for this actor
        first_conv = active_convs[0]
        model_key = first_conv.models[actor_idx]
        model_config = self.config_manager.get_model_config(model_key)
        
        # Create batch provider
        batch_provider = AnthropicBatchProvider(
            config=model_config,
            api_key=api_key,
            enable_caching=True
        )
        
        # Prepare batch requests
        requests_map = {}
        for conv_config in active_convs:
            state = self.state_manager.get_state(conv_config.id)
            if not state:
                continue
            
            context = state.contexts[actor_idx]
            messages = context.get_messages()
            system_prompt = context.system_prompt
            
            custom_id = f"{conv_config.id}_turn{turn}_actor{actor_idx}"
            
            batch_provider.add_request(
                messages=messages,
                system_prompt=system_prompt,
                custom_id=custom_id
            )
            
            requests_map[custom_id] = conv_config.id
        
        num_requests = len(requests_map)
        self._log("INFO", f"Turn {turn}, Actor {actor_idx}: Submitting {num_requests} requests")
        
        # Submit and wait for batch
        batch_id = batch_provider.submit_batch()
        
        def progress_callback(status):
            if self.verbose:
                counts = status.get("request_counts", {})
                succeeded = counts.get("succeeded", 0)
                processing = counts.get("processing", 0)
                errored = counts.get("errored", 0)
                
                if num_requests > 0:
                    pct = (succeeded / num_requests) * 100
                    self._log("INFO", f"    Progress: {succeeded}/{num_requests} ({pct:.1f}%) | "
                              f"Processing: {processing} | Errors: {errored}")
        
        batch_provider.wait_for_batch(batch_id, callback=progress_callback)
        batch_results = batch_provider.get_batch_results(batch_id)
        
        # Process results
        self._process_batch_results(
            batch_results,
            requests_map,
            turn,
            actor_idx
        )
        
        self._log("INFO", f"Turn {turn}, Actor {actor_idx}: Complete")
    
    def _process_batch_results(
        self,
        batch_results: List[Dict],
        requests_map: Dict[str, str],
        turn: int,
        actor_idx: int
    ) -> None:
        """
        Process results from a batch execution.
        
        Args:
            batch_results: Results from batch API
            requests_map: Mapping of custom IDs to conversation IDs
            turn: Turn number
            actor_idx: Actor index
        """
        for result in batch_results:
            custom_id = result["custom_id"]
            if custom_id not in requests_map:
                continue
            
            conv_id = requests_map[custom_id]
            state = self.state_manager.get_state(conv_id)
            if not state:
                continue
            
            conv_config = state.config
            
            if result["result_type"] == "succeeded":
                self._process_successful_result(
                    result,
                    state,
                    turn,
                    actor_idx
                )
            else:
                error = result["result"].error if hasattr(result["result"], "error") else None
                error_msg = str(error) if error else "Unknown error"
                self._log("WARN", f"Error in {conv_id}, turn {turn}, actor {actor_idx}: {error_msg}")
                
                state.logger.log_error(
                    "BatchAPIError",
                    error_msg,
                    {"turn": turn, "actor": actor_idx}
                )
    
    def _process_successful_result(
        self,
        result: Dict,
        state: Any,
        turn: int,
        actor_idx: int
    ) -> None:
        """
        Process a successful batch result.
        
        Args:
            result: Batch API result
            state: Conversation state
            turn: Turn number
            actor_idx: Actor index
        """
        message = result["result"].message
        content = extract_assistant_text(message.content)
        usage = message.usage
        
        input_tokens = usage.input_tokens
        output_tokens = usage.output_tokens
        total_tokens = input_tokens + output_tokens
        
        state.total_tokens += total_tokens
        
        # Calculate cost with 50% batch discount
        model_cfg = self.config_manager.get_model_config(
            state.config.models[actor_idx]
        )
        input_cost = input_tokens * model_cfg.cost_per_input_token * 0.5
        output_cost = output_tokens * model_cfg.cost_per_output_token * 0.5
        state.total_cost += input_cost + output_cost
        
        # Log turn
        actor_name = f"lm{actor_idx + 1}"
        state.logger.log_turn(
            turn=turn,
            actor=actor_name,
            model=state.config.models[actor_idx],
            response=content,
            tokens_used=total_tokens,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=None
        )
        
        # Update all contexts
        for other_context in state.contexts:
            role = "assistant" if other_context == state.contexts[actor_idx] else "user"
            other_context.add_message(role, content)
        
        state.completed_turns = turn + 1
