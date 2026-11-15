"""
Streaming renderer for WebSocket-based message delivery.

Emits events via callbacks instead of rendering to terminal,
enabling real-time streaming to web clients.
"""

from typing import Callable, Dict, Any, Optional
from datetime import datetime

from backrooms.rendering.base import AbstractRenderer
from backrooms.core.models import ModelResponse


class StreamingRenderer(AbstractRenderer):
    """
    Renderer that emits events via callback for WebSocket streaming.
    
    Instead of rendering to terminal, this renderer sends structured
    events to a callback function that can forward them to WebSocket
    clients.
    
    Event types:
    - session_start: Conversation started
    - session_end: Conversation completed
    - message: New message from a model
    - typing: Model is generating (if streaming enabled)
    - intervention: Human intervention added
    - error: Error occurred
    """
    
    def __init__(self, callback: Callable[[Dict[str, Any]], None]):
        """
        Initialize the streaming renderer.
        
        Args:
            callback: Function to call with event dictionaries
        """
        self.callback = callback
        self.session_info: Dict[str, Any] = {}
    
    def render_session_start(self, session_info: Dict[str, Any]) -> None:
        """
        Emit session start event.
        
        Args:
            session_info: Session metadata including models, template, etc.
        """
        self.session_info = session_info
        
        self.callback({
            "type": "session_start",
            "timestamp": datetime.now().isoformat(),
            "session_id": session_info.get("session_id"),
            "models": session_info.get("models", []),
            "template": session_info.get("template"),
            "max_turns": session_info.get("max_turns")
        })
    
    def render_session_end(self, stats: Dict[str, Any]) -> None:
        """
        Emit session end event with statistics.
        
        Args:
            stats: Session statistics
        """
        self.callback({
            "type": "session_end",
            "timestamp": datetime.now().isoformat(),
            "session_id": self.session_info.get("session_id"),
            "stats": {
                "total_turns": stats.get("total_turns", 0),
                "total_tokens": stats.get("total_tokens", 0),
                "total_cost": stats.get("total_cost", 0.0),
                "duration_seconds": stats.get("duration_seconds", 0),
                "tokens_by_type": stats.get("tokens_by_type", {})
            }
        })
    
    def render_response(
        self,
        actor: str,
        response: ModelResponse,
        turn: int,
        template: str
    ) -> None:
        """
        Emit message event for a model response.
        
        Args:
            actor: Actor identifier (lm1, lm2)
            response: Model response object
            turn: Current turn number
            template: Template name
        """
        self.callback({
            "type": "message",
            "timestamp": datetime.now().isoformat(),
            "actor": actor,
            "turn": turn,
            "content": response.text,
            "tokens": response.tokens_used,
            "input_tokens": response.input_tokens,
            "output_tokens": response.output_tokens,
            "latency_ms": response.latency_ms,
            "cost": response.cost
        })
    
    def render_typing(self, actor: str, model: str, turn: int) -> None:
        """
        Emit typing indicator event.
        
        Args:
            actor: Actor identifier
            model: Model being used
            turn: Current turn number
        """
        self.callback({
            "type": "typing",
            "timestamp": datetime.now().isoformat(),
            "actor": actor,
            "model": model,
            "turn": turn
        })
    
    def render_intervention(self, source: str, message: str) -> None:
        """
        Emit intervention event.
        
        Args:
            source: Intervention source
            message: Intervention content
        """
        self.callback({
            "type": "intervention",
            "timestamp": datetime.now().isoformat(),
            "source": source,
            "message": message
        })
    
    def render_error(self, error_type: str, error_message: str) -> None:
        """
        Emit error event.
        
        Args:
            error_type: Error type/category
            error_message: Error description
        """
        self.callback({
            "type": "error",
            "timestamp": datetime.now().isoformat(),
            "error_type": error_type,
            "error_message": error_message
        })
    
    def render_status(self, status: str, details: Optional[Dict[str, Any]] = None) -> None:
        """
        Emit status change event.
        
        Args:
            status: New status (running, paused, stopped, etc.)
            details: Additional status details
        """
        event = {
            "type": "status",
            "timestamp": datetime.now().isoformat(),
            "status": status
        }
        if details:
            event.update(details)
        
        self.callback(event)
