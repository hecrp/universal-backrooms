"""
Batch runner - execute multiple conversations from configuration.

Orchestrates batch execution using specialized executors for different
execution strategies (threads, Anthropic Batch API).
"""

import os
import sys
import time
import json
import datetime
import subprocess
from typing import Dict, Optional, Any
from pathlib import Path

from backrooms.orchestration.batch_config import BatchConfig
from backrooms.core.config import ConfigurationManager


class BatchRunner:
    """
    Execute multiple conversations in parallel from configuration.
    
    Features:
    - Automatic executor selection based on model configuration
    - Parallel execution with configurable concurrency
    - Automatic Anthropic Batch API detection for 50% discount
    - Structured logging per conversation
    - Progress reporting and summary statistics
    - Background execution support
    """
    
    def __init__(
        self,
        config: BatchConfig,
        config_path: str = "config.json",
        force_batch_api: bool = False,
        verbose: bool = False,
        quiet: bool = False
    ):
        """
        Initialize the batch runner.
        
        Args:
            config: Batch configuration
            config_path: Path to model configuration file
            force_batch_api: Force Anthropic Batch API usage
            verbose: Enable verbose output
            quiet: Minimal output mode
        """
        self.config = config
        self.config_manager = ConfigurationManager(config_path)
        self.force_batch_api = force_batch_api
        self.verbose = verbose
        self.quiet = quiet
        
        os.makedirs(self.config.output_directory, exist_ok=True)
        
        self._all_anthropic = self._check_all_anthropic()
        
        if force_batch_api and not self._all_anthropic:
            raise ValueError(
                "Cannot force Anthropic Batch API: not all models are Anthropic. "
                "Use only Anthropic models (opus, opus45, opus46, opus47, opus55, sonnet, sonnet55, haiku, haiku55) or remove --use-batch-api."
            )
        
        self.use_anthropic_batch = force_batch_api or self._all_anthropic
        
        # Initialize the appropriate executor
        self.executor = self._create_executor()
    
    def _check_all_anthropic(self) -> bool:
        """Check if all conversations use only Anthropic models."""
        for conv_config in self.config.conversations:
            for model_key in conv_config.models:
                try:
                    model_config = self.config_manager.get_model_config(model_key)
                    if model_config.company != "anthropic":
                        return False
                except Exception:
                    return False
        return True
    
    def _create_executor(self):
        """
        Create the appropriate executor based on configuration.
        
        Returns:
            BatchExecutorBase implementation
        """
        if self.use_anthropic_batch:
            from backrooms.orchestration.batch_executor_anthropic import AnthropicBatchExecutor
            return AnthropicBatchExecutor(
                self.config,
                self.config_manager,
                verbose=self.verbose,
                quiet=self.quiet
            )
        else:
            from backrooms.orchestration.batch_executor_threads import ThreadPoolExecutor
            return ThreadPoolExecutor(
                self.config,
                self.config_manager,
                verbose=self.verbose,
                quiet=self.quiet
            )
    
    def _log(self, level: str, message: str) -> None:
        """Log a message with appropriate formatting."""
        if self.quiet and level == "INFO":
            return
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] [{level}] {message}")
    
    def run(self) -> None:
        """Execute all conversations in the batch."""
        total = len(self.config.conversations)
        
        if total == 0:
            self._log("ERROR", "No conversations configured in batch")
            return
        
        self._log("INFO", f"Starting batch with {total} conversations")
        self._log("INFO", f"Parallel limit: {self.config.parallel_limit}")
        self._log("INFO", f"Output directory: {self.config.output_directory}")
        
        if self.config.description:
            self._log("INFO", f"Description: {self.config.description}")
        
        if self.use_anthropic_batch:
            mode = "FORCED" if self.force_batch_api else "AUTO"
            self._log("INFO", f"Mode: Anthropic Batch API (50% discount) [{mode}]")
            self._log("WARN", "Async processing - may take several minutes")
        else:
            self._log("INFO", "Mode: Parallel threads (immediate responses)")
        
        start_time = time.time()
        
        # Execute using the selected executor
        self.executor.execute()
        
        total_time = time.time() - start_time
        
        # Print and save summary
        self._print_summary(total_time)
        self._save_summary(total_time)
    
    @staticmethod
    def run_in_background(
        batch_config_path: str,
        model_config_path: str = "config.json",
        force_batch_api: bool = False,
        pid_file: Optional[str] = None,
        log_file: Optional[str] = None
    ) -> int:
        """
        Start batch execution in a background process.
        
        Args:
            batch_config_path: Path to batch configuration file
            model_config_path: Path to model configuration file
            force_batch_api: Force Anthropic Batch API
            pid_file: Path to write process ID
            log_file: Path for stdout/stderr redirection
        
        Returns:
            Process ID of the background process
        """
        cmd = [
            sys.executable,
            "-c",
            f"""
import sys
sys.path.insert(0, '.')
from backrooms.orchestration.batch_runner import BatchRunner
from backrooms.orchestration.batch_config import BatchConfig

config_path = '{batch_config_path}'
if config_path.endswith('.yaml') or config_path.endswith('.yml'):
    config = BatchConfig.from_yaml(config_path)
else:
    config = BatchConfig.from_json(config_path)

runner = BatchRunner(
    config,
    config_path='{model_config_path}',
    force_batch_api={force_batch_api}
)
runner.run()
"""
        ]
        
        log_path = log_file or f"batch_background_{int(time.time())}.log"
        
        with open(log_path, 'w') as log_f:
            process = subprocess.Popen(
                cmd,
                stdout=log_f,
                stderr=subprocess.STDOUT,
                start_new_session=True
            )
        
        if pid_file:
            with open(pid_file, 'w') as f:
                f.write(str(process.pid))
        
        return process.pid
    
    def _print_summary(self, total_time: float) -> None:
        """Print batch execution summary."""
        summary = self.executor.get_summary()
        results = self.executor.get_results()
        errors = self.executor.get_errors()
        
        self._log("INFO", "=" * 60)
        self._log("INFO", "BATCH SUMMARY")
        self._log("INFO", "=" * 60)
        self._log("INFO", f"Successful: {summary['successful']}/{summary['total']}")
        self._log("INFO", f"Failed: {summary['failed']}/{summary['total']}")
        self._log("INFO", f"Total time: {total_time:.1f}s")
        
        if results:
            if summary['total_cost'] > 0:
                self._log("INFO", f"Total cost: ${summary['total_cost']:.4f}")
            self._log("INFO", f"Total turns: {summary['total_turns']}")
            if summary['total_tokens'] > 0:
                self._log("INFO", f"Total tokens: {summary['total_tokens']:,}")
            
            if self.verbose:
                self._log("INFO", "Completed conversations:")
                for conv_id, result in results.items():
                    desc = result.get('description', '')
                    self._log("INFO", f"  - {conv_id}: {desc}")
                    self._log("INFO", f"    {result.get('turns', 0)} turns, "
                              f"${result.get('total_cost', 0):.4f}, "
                              f"{result.get('duration', 0):.1f}s")
        
        if errors:
            self._log("ERROR", "Failed conversations:")
            for conv_id, error in errors.items():
                self._log("ERROR", f"  - {conv_id}: {type(error).__name__} - {str(error)[:100]}")
        
        self._log("INFO", "=" * 60)
    
    def _save_summary(self, total_time: float) -> None:
        """Save batch summary to JSON file."""
        summary = self.executor.get_summary()
        results = self.executor.get_results()
        errors = self.executor.get_errors()
        
        summary_data = {
            "batch_config": {
                "parallel_limit": self.config.parallel_limit,
                "description": self.config.description,
                "output_directory": self.config.output_directory
            },
            "summary": {
                "total_conversations": len(self.config.conversations),
                "successful": summary['successful'],
                "failed": summary['failed'],
                "total_time": total_time,
                "total_cost": summary['total_cost'],
                "total_turns": summary['total_turns'],
                "total_tokens": summary['total_tokens']
            },
            "results": list(results.values()),
            "errors": {
                conv_id: {
                    "type": type(error).__name__,
                    "message": str(error)
                }
                for conv_id, error in errors.items()
            }
        }
        
        summary_path = os.path.join(
            self.config.output_directory,
            f"batch_summary_{int(time.time())}.json"
        )
        
        try:
            with open(summary_path, 'w', encoding='utf-8') as f:
                json.dump(summary_data, f, indent=2, ensure_ascii=False)
            self._log("INFO", f"Summary saved to: {summary_path}")
        except Exception as e:
            self._log("WARN", f"Failed to save summary: {e}")
