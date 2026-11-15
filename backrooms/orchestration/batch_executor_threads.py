"""
Thread pool executor for batch execution.

Executes multiple conversations in parallel using a thread pool.
Provides immediate responses but at full cost.
"""

import time
import concurrent.futures
from typing import Dict, List, Any

from backrooms.orchestration.batch_executor_base import BatchExecutorBase, LoggingMixin
from backrooms.orchestration.batch_config import BatchConfig, ConversationConfig
from backrooms.orchestration.runner import ConversationRunner
from backrooms.core.config import ConfigurationManager


class ThreadPoolExecutor(BatchExecutorBase, LoggingMixin):
    """
    Executes batch conversations using a thread pool.
    
    Features:
    - Configurable parallelism
    - Immediate responses
    - Works with any provider combination
    """
    
    def __init__(
        self,
        config: BatchConfig,
        config_manager: ConfigurationManager,
        verbose: bool = False,
        quiet: bool = False
    ):
        """
        Initialize the thread pool executor.
        
        Args:
            config: Batch configuration
            config_manager: Model configuration manager
            verbose: Enable verbose output
            quiet: Minimal output mode
        """
        super().__init__(config, config_manager, verbose, quiet)
    
    def supports_batch(self, conversations: List[ConversationConfig]) -> bool:
        """
        Thread pool supports any conversation configuration.
        
        Args:
            conversations: List of conversation configurations
        
        Returns:
            Always True (thread pool is universal)
        """
        return True
    
    def execute(self) -> None:
        """Execute all conversations using thread pool."""
        total = len(self.config.conversations)
        self._log("INFO", "-" * 60)
        
        start_time = time.time()
        
        with concurrent.futures.ThreadPoolExecutor(
            max_workers=self.config.parallel_limit
        ) as executor:
            future_to_config = {
                executor.submit(self._run_conversation, conv): conv
                for conv in self.config.conversations
            }
            
            completed = 0
            for future in concurrent.futures.as_completed(future_to_config):
                conv_config = future_to_config[future]
                completed += 1
                
                try:
                    result = future.result()
                    self.results[conv_config.id] = result
                    self._log("INFO", f"[{completed}/{total}] {conv_config.id}: Complete")
                    if result.get('turns'):
                        self._log("INFO", f"    {result['turns']} turns | "
                                  f"${result.get('total_cost', 0):.4f} | "
                                  f"{result['duration']:.1f}s")
                
                except Exception as e:
                    self.errors[conv_config.id] = e
                    self._log("ERROR", f"[{completed}/{total}] {conv_config.id}: Failed")
                    self._log("ERROR", f"    {type(e).__name__}: {str(e)}")
                
                self._log("INFO", "-" * 60)
    
    def _run_conversation(self, conv_config: ConversationConfig) -> Dict[str, Any]:
        """
        Execute a single conversation.
        
        Args:
            conv_config: Conversation configuration
        
        Returns:
            Result dictionary
        """
        self._log("INFO", f"Starting {conv_config.id}: {conv_config.description or 'No description'}")
        
        start_time = time.time()
        
        locks = conv_config.aesthetic_locks()
        runner = ConversationRunner(
            models=conv_config.models,
            template=conv_config.template,
            max_turns=conv_config.max_turns,
            interactive=False,
            use_rich=False,
            language=conv_config.language,
            mode=conv_config.mode,
            quiet=True,
            seed=locks["seed"],
            palette=locks["palette"],
            charset=locks["charset"],
            composition=locks["composition"],
        )
        
        runner.run()
        
        duration = time.time() - start_time
        stats = runner.get_session_stats()
        
        return {
            "id": conv_config.id,
            "description": conv_config.description,
            "models": conv_config.models,
            "template": conv_config.template,
            "turns": stats.get("total_turns", 0),
            "total_cost": stats.get("total_cost", 0.0),
            "total_tokens": stats.get("total_tokens", 0),
            "duration": duration,
            "log_path": runner.json_log_path
        }
