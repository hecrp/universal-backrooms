"""
Structured logger for conversation sessions.

Generates JSON log files with complete session metadata, conversation
history, and events for later analysis and visualization.
"""

import logging
import json
import os
from datetime import datetime
from typing import Any, Dict, Optional, List


class StructuredLogger:
    """
    Logger that generates structured JSON logs for conversations.
    
    Captures all conversation turns, events, errors, and metadata
    in a format compatible with the log-viewer application.
    
    Features:
    - Per-turn token and cost tracking
    - Cumulative session statistics
    - Event and error logging
    - JSON export for visualization
    """
    
    def __init__(
        self,
        log_dir: str = "BackroomsLogs",
        session_id: str = None,
        models: List[str] = None,
        template: str = None,
        language: str = "en",
        verbose: bool = False
    ):
        """
        Initialize the structured logger.
        
        Args:
            log_dir: Base directory for log files
            session_id: Unique session identifier
            models: List of model identifiers
            template: Template name
            language: Template language code
            verbose: Enable verbose console output
        """
        self.log_dir = log_dir
        self.session_id = session_id or datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_start = datetime.now()
        self.verbose = verbose
        
        os.makedirs(log_dir, exist_ok=True)
        
        self.logger = logging.getLogger(f"backrooms_{self.session_id}")
        self.logger.setLevel(logging.DEBUG if verbose else logging.INFO)
        
        if not self.logger.handlers:
            console_handler = logging.StreamHandler()
            console_handler.setLevel(logging.DEBUG if verbose else logging.INFO)
            console_formatter = logging.Formatter(
                '%(asctime)s [%(levelname)s] %(message)s',
                datefmt='%H:%M:%S'
            )
            console_handler.setFormatter(console_formatter)
            self.logger.addHandler(console_handler)
        
        self.log_data = {
            "session_id": self.session_id,
            "metadata": {
                "start_time": self.session_start.isoformat(),
                "end_time": None,
                "duration_seconds": None,
                "models": models or [],
                "template": template,
                "language": language
            },
            "conversation": [],
            "events": [],
            "cost_summary": {
                "total_cost": 0.0,
                "total_input_tokens": 0,
                "total_output_tokens": 0,
                "cost_by_model": {}
            }
        }
        
        self.json_log_path = None
        
        # Initialize cost tracking per model
        if models:
            for model in models:
                if model not in self.log_data["cost_summary"]["cost_by_model"]:
                    self.log_data["cost_summary"]["cost_by_model"][model] = {
                        "input_tokens": 0,
                        "output_tokens": 0,
                        "cost": 0.0
                    }
    
    def set_json_log_path(self, filename: str) -> None:
        """
        Set the path for the JSON log file.
        
        Args:
            filename: Path for the log file
        """
        # Normalize path to avoid double extensions
        if filename.endswith('.json'):
            self.json_log_path = filename
        else:
            base_name = filename.replace('.txt', '')
            self.json_log_path = f"{base_name}.json"
    
    def log_turn(
        self,
        turn: int,
        actor: str,
        model: str,
        response: str,
        tokens_used: Optional[int] = None,
        input_tokens: Optional[int] = None,
        output_tokens: Optional[int] = None,
        latency_ms: Optional[float] = None,
        cost: Optional[float] = None
    ) -> None:
        """
        Log a conversation turn.
        
        Args:
            turn: Turn number
            actor: Actor identifier
            model: Model identifier
            response: Response text
            tokens_used: Total tokens consumed
            input_tokens: Input token count
            output_tokens: Output token count
            latency_ms: Response latency in milliseconds
            cost: Cost for this turn in USD (if known)
        """
        turn_data = {
            "turn": turn,
            "timestamp": datetime.now().isoformat(),
            "actor": actor,
            "model": model,
            "content": response,
            "tokens": {
                "total": tokens_used,
                "input": input_tokens,
                "output": output_tokens
            },
            "latency_ms": latency_ms,
            "cost": cost
        }
        
        self.log_data["conversation"].append(turn_data)
        
        # Update cost summary
        self._update_cost_summary(model, input_tokens, output_tokens, cost)
        
        # Console logging
        log_msg = f"Turn {turn} | {actor}"
        if tokens_used:
            log_msg += f" | Tokens: {tokens_used}"
        if latency_ms:
            log_msg += f" | Latency: {latency_ms:.0f}ms"
        if cost:
            log_msg += f" | Cost: ${cost:.6f}"
        self.logger.info(log_msg)
    
    def _update_cost_summary(
        self,
        model: str,
        input_tokens: Optional[int],
        output_tokens: Optional[int],
        cost: Optional[float]
    ) -> None:
        """
        Update the cumulative cost summary.
        
        Args:
            model: Model identifier
            input_tokens: Input tokens for this turn
            output_tokens: Output tokens for this turn
            cost: Cost for this turn
        """
        cost_summary = self.log_data["cost_summary"]
        
        if input_tokens:
            cost_summary["total_input_tokens"] += input_tokens
        if output_tokens:
            cost_summary["total_output_tokens"] += output_tokens
        if cost:
            cost_summary["total_cost"] += cost
        
        # Update per-model tracking
        if model not in cost_summary["cost_by_model"]:
            cost_summary["cost_by_model"][model] = {
                "input_tokens": 0,
                "output_tokens": 0,
                "cost": 0.0
            }
        
        model_stats = cost_summary["cost_by_model"][model]
        if input_tokens:
            model_stats["input_tokens"] += input_tokens
        if output_tokens:
            model_stats["output_tokens"] += output_tokens
        if cost:
            model_stats["cost"] += cost
    
    def log_event(self, event_type: str, data: Dict[str, Any]) -> None:
        """
        Log a general event.
        
        Args:
            event_type: Event type identifier
            data: Event data
        """
        event = {
            "type": event_type,
            "timestamp": datetime.now().isoformat(),
            "data": data
        }
        self.log_data["events"].append(event)
    
    def log_error(
        self,
        error_type: str,
        error_msg: str,
        details: Optional[Dict] = None
    ) -> None:
        """
        Log an error.
        
        Args:
            error_type: Error type/category
            error_msg: Error message
            details: Additional error details
        """
        self.log_event("error", {
            "error_type": error_type,
            "error_msg": error_msg,
            "details": details or {}
        })
        self.logger.error(f"{error_type}: {error_msg}")
    
    def log_intervention(self, source: str, message: str) -> None:
        """
        Log a human intervention.
        
        Args:
            source: Intervention source
            message: Intervention content
        """
        self.log_event("intervention", {
            "source": source,
            "message": message
        })
        self.logger.info(f"Intervention from {source}")
    
    def save_json_log(self) -> None:
        """Save the complete log to a JSON file."""
        if not self.json_log_path:
            self.logger.warning("No JSON log path set, skipping save")
            return
        
        self.log_data["metadata"]["end_time"] = datetime.now().isoformat()
        duration = (datetime.now() - self.session_start).total_seconds()
        self.log_data["metadata"]["duration_seconds"] = duration
        
        try:
            # Ensure directory exists
            log_dir = os.path.dirname(self.json_log_path)
            if log_dir:
                os.makedirs(log_dir, exist_ok=True)
            
            with open(self.json_log_path, 'w', encoding='utf-8') as f:
                json.dump(self.log_data, f, indent=2, ensure_ascii=False)
            self.logger.info(f"Log saved: {self.json_log_path}")
        except Exception as e:
            self.logger.error(f"Failed to save log: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get current session statistics.
        
        Returns:
            Dictionary with session statistics including:
            - session_id: Session identifier
            - duration_seconds: Elapsed time
            - total_turns: Number of conversation turns
            - total_tokens: Total tokens consumed
            - total_cost: Total cost in USD
            - avg_cost_per_turn: Average cost per turn
            - tokens_by_type: Breakdown of input/output tokens
        """
        duration = (datetime.now() - self.session_start).total_seconds()
        total_turns = len(self.log_data["conversation"])
        
        cost_summary = self.log_data["cost_summary"]
        total_tokens = cost_summary["total_input_tokens"] + cost_summary["total_output_tokens"]
        total_cost = cost_summary["total_cost"]
        
        # Calculate from conversation if cost_summary wasn't updated
        if total_tokens == 0:
            total_tokens = sum(
                turn["tokens"]["total"] or 0
                for turn in self.log_data["conversation"]
            )
        
        stats = {
            "session_id": self.session_id,
            "duration_seconds": duration,
            "total_turns": total_turns,
            "total_tokens": total_tokens,
            "total_cost": total_cost,
            "tokens_by_type": {
                "input": cost_summary["total_input_tokens"],
                "output": cost_summary["total_output_tokens"]
            }
        }
        
        # Calculate average cost per turn
        if total_turns > 0 and total_cost > 0:
            stats["avg_cost_per_turn"] = total_cost / total_turns
        
        return stats
    
    def get_cost_breakdown(self) -> Dict[str, Any]:
        """
        Get detailed cost breakdown by model.
        
        Returns:
            Dictionary with cost information per model
        """
        return self.log_data["cost_summary"].copy()