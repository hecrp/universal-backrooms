"""
Base executor interface for batch execution strategies.

Defines the contract for batch execution implementations, allowing
different execution strategies (threads, Anthropic Batch API, etc.)
to be used interchangeably.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any, Callable

from backrooms.orchestration.batch_config import BatchConfig, ConversationConfig
from backrooms.core.config import ConfigurationManager


class BatchExecutorBase(ABC):
    """
    Abstract base class for batch execution strategies.
    
    Implementations handle the actual execution of multiple conversations,
    whether via thread pools, batch APIs, or other mechanisms.
    """
    
    def __init__(
        self,
        config: BatchConfig,
        config_manager: ConfigurationManager,
        verbose: bool = False,
        quiet: bool = False
    ):
        """
        Initialize the executor.
        
        Args:
            config: Batch configuration
            config_manager: Model configuration manager
            verbose: Enable verbose output
            quiet: Minimal output mode
        """
        self.config = config
        self.config_manager = config_manager
        self.verbose = verbose
        self.quiet = quiet
        
        self.results: Dict[str, Dict[str, Any]] = {}
        self.errors: Dict[str, Exception] = {}
    
    @abstractmethod
    def execute(self) -> None:
        """
        Execute all conversations in the batch.
        
        Results are stored in self.results and errors in self.errors.
        """
        pass
    
    @abstractmethod
    def supports_batch(self, conversations: List[ConversationConfig]) -> bool:
        """
        Check if this executor supports the given conversations.
        
        Args:
            conversations: List of conversation configurations
        
        Returns:
            True if all conversations can be executed by this executor
        """
        pass
    
    def get_results(self) -> Dict[str, Dict[str, Any]]:
        """
        Get execution results.
        
        Returns:
            Dictionary mapping conversation IDs to result data
        """
        return self.results.copy()
    
    def get_errors(self) -> Dict[str, Exception]:
        """
        Get execution errors.
        
        Returns:
            Dictionary mapping conversation IDs to exceptions
        """
        return self.errors.copy()
    
    def get_summary(self) -> Dict[str, Any]:
        """
        Get execution summary statistics.
        
        Returns:
            Dictionary with summary statistics
        """
        return {
            "successful": len(self.results),
            "failed": len(self.errors),
            "total": len(self.results) + len(self.errors),
            "total_cost": sum(r.get("total_cost", 0) for r in self.results.values()),
            "total_turns": sum(r.get("turns", 0) for r in self.results.values()),
            "total_tokens": sum(r.get("total_tokens", 0) for r in self.results.values())
        }


class LoggingMixin:
    """
    Mixin providing consistent logging for batch executors.
    """
    
    quiet: bool
    verbose: bool
    
    def _log(self, level: str, message: str) -> None:
        """
        Log a message with appropriate formatting.
        
        Args:
            level: Log level (INFO, WARN, ERROR)
            message: Message to log
        """
        import datetime
        
        if self.quiet and level == "INFO":
            return
        
        timestamp = datetime.datetime.now().strftime("%H:%M:%S")
        print(f"[{timestamp}] [{level}] {message}")
