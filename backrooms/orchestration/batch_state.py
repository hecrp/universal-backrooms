"""
Batch conversation state management.

Manages the state of conversations during batch execution, including
context tracking, logging, and result aggregation.
"""

import os
import datetime
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from pathlib import Path

from backrooms.core.models import ConversationContext
from backrooms.orchestration.batch_config import ConversationConfig
from utils.logger import StructuredLogger


@dataclass
class ConversationState:
    """
    Tracks the state of a single conversation during batch execution.
    
    Attributes:
        conv_id: Unique conversation identifier
        config: Conversation configuration
        contexts: List of actor conversation contexts
        session_id: Generated session identifier
        logger: Structured logger for this conversation
        json_log_path: Path to the JSON log file
        completed_turns: Number of completed turns
        total_tokens: Total tokens consumed
        total_cost: Total cost in USD
        start_time: Execution start time
    """
    conv_id: str
    config: ConversationConfig
    contexts: List[ConversationContext]
    session_id: str
    logger: StructuredLogger
    json_log_path: str
    completed_turns: int = 0
    total_tokens: int = 0
    total_cost: float = 0.0
    start_time: Optional[datetime.datetime] = None
    
    def to_result(self, duration: float) -> Dict[str, Any]:
        """
        Convert state to a result dictionary.
        
        Args:
            duration: Execution duration in seconds
        
        Returns:
            Result dictionary for this conversation
        """
        return {
            "id": self.conv_id,
            "description": self.config.description,
            "models": self.config.models,
            "template": self.config.template,
            "turns": self.completed_turns,
            "total_cost": self.total_cost,
            "total_tokens": self.total_tokens,
            "duration": duration,
            "log_path": self.json_log_path,
            "session_id": self.session_id
        }


class BatchStateManager:
    """
    Manages state for all conversations in a batch execution.
    
    Handles state initialization, updates, and result aggregation.
    """
    
    def __init__(self, output_directory: str):
        """
        Initialize the state manager.
        
        Args:
            output_directory: Base directory for log output
        """
        self.output_directory = output_directory
        self.states: Dict[str, ConversationState] = {}
    
    def initialize_state(
        self,
        conv_config: ConversationConfig,
        contexts: List[ConversationContext]
    ) -> ConversationState:
        """
        Initialize state for a conversation.
        
        Args:
            conv_config: Conversation configuration
            contexts: Initial conversation contexts
        
        Returns:
            Initialized conversation state
        """
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        template_safe = conv_config.template.replace('/', '_')
        session_id = f"{'_'.join(conv_config.models)}_{template_safe}_{timestamp}"
        
        logger = StructuredLogger(
            log_dir=self.output_directory,
            session_id=session_id,
            models=conv_config.models,
            template=conv_config.template,
            language=conv_config.language
        )
        
        log_dir = self._create_log_directory(conv_config.template)
        json_log_path = os.path.join(log_dir, f"{session_id}.json")
        logger.set_json_log_path(json_log_path)
        
        state = ConversationState(
            conv_id=conv_config.id,
            config=conv_config,
            contexts=contexts,
            session_id=session_id,
            logger=logger,
            json_log_path=json_log_path,
            start_time=datetime.datetime.now()
        )
        
        self.states[conv_config.id] = state
        return state
    
    def get_state(self, conv_id: str) -> Optional[ConversationState]:
        """
        Get state for a conversation.
        
        Args:
            conv_id: Conversation identifier
        
        Returns:
            Conversation state or None if not found
        """
        return self.states.get(conv_id)
    
    def update_tokens(
        self,
        conv_id: str,
        input_tokens: int,
        output_tokens: int,
        cost_multiplier: float = 1.0
    ) -> None:
        """
        Update token counts and costs for a conversation.
        
        Args:
            conv_id: Conversation identifier
            input_tokens: Number of input tokens
            output_tokens: Number of output tokens
            cost_multiplier: Cost multiplier (e.g., 0.5 for batch API)
        """
        state = self.states.get(conv_id)
        if not state:
            return
        
        total_tokens = input_tokens + output_tokens
        state.total_tokens += total_tokens
        
        # Cost calculation would need model config
        # This is a placeholder for the update logic
    
    def increment_turn(self, conv_id: str) -> None:
        """
        Increment the completed turn count.
        
        Args:
            conv_id: Conversation identifier
        """
        state = self.states.get(conv_id)
        if state:
            state.completed_turns += 1
    
    def save_all_logs(self) -> None:
        """Save JSON logs for all conversations."""
        for state in self.states.values():
            state.logger.save_json_log()
    
    def get_all_results(self, total_duration: float) -> Dict[str, Dict[str, Any]]:
        """
        Get results for all conversations.
        
        Args:
            total_duration: Total batch duration in seconds
        
        Returns:
            Dictionary mapping conversation IDs to result dictionaries
        """
        results = {}
        for conv_id, state in self.states.items():
            if state.start_time:
                duration = (datetime.datetime.now() - state.start_time).total_seconds()
            else:
                duration = total_duration
            results[conv_id] = state.to_result(duration)
        return results
    
    def _create_log_directory(self, template: str) -> str:
        """
        Create organized log directory structure.
        
        Args:
            template: Template name
        
        Returns:
            Path to the log directory
        """
        now = datetime.datetime.now()
        
        category = template.replace('_es', '').replace('_en', '')
        if '/' in category:
            category = category.split('/')[-1]
        
        log_path = os.path.join(
            self.output_directory,
            now.strftime("%Y"),
            now.strftime("%m"),
            now.strftime("%d"),
            category
        )
        
        os.makedirs(log_path, exist_ok=True)
        return log_path
