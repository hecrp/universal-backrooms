"""
Conversation Runner Service

Manages conversation lifecycle and provides integration
with the backrooms module for running AI conversations.
"""

import asyncio
import uuid
from datetime import datetime
from typing import List, Dict, Any, Optional, Callable
from dataclasses import dataclass, field
from pathlib import Path
from threading import Lock, Event
import json

# Import backrooms modules
from backrooms.core.config import ConfigurationManager
from backrooms.core.models import ModelResponse


@dataclass
class ConversationConfig:
    """Configuration for a new conversation."""
    models: List[str]
    template: str
    language: str = "en"
    max_turns: int = 50
    mode: str = "standard"


@dataclass
class ConversationState:
    """State of a running conversation."""
    id: str
    config: ConversationConfig
    status: str = "created"  # created, running, paused, completed, stopped, error
    current_turn: int = 0
    messages: List[Dict[str, Any]] = field(default_factory=list)
    total_tokens: int = 0
    total_cost: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error: Optional[str] = None
    
    # Control events
    pause_event: Event = field(default_factory=Event)
    stop_event: Event = field(default_factory=Event)
    
    def __post_init__(self):
        # Ensure events are created
        if not isinstance(self.pause_event, Event):
            self.pause_event = Event()
        if not isinstance(self.stop_event, Event):
            self.stop_event = Event()


class ConversationManager:
    """
    Manages multiple conversation sessions.
    
    Handles:
    - Loading available models and templates
    - Creating and running conversations
    - Tracking conversation state
    - Broadcasting messages via callbacks
    """
    
    def __init__(self, config_path: str = None):
        """Initialize the conversation manager."""
        # Find config.json in parent directories
        if config_path is None:
            base_path = Path(__file__).parent.parent.parent.parent
            config_path = str(base_path / "config.json")
        
        self.config_path = config_path
        self.config_manager = ConfigurationManager(config_path)
        self.templates_dir = Path(__file__).parent.parent.parent.parent / "templates"
        
        self.conversations: Dict[str, ConversationState] = {}
        self.message_callbacks: Dict[str, List[Callable]] = {}
        self._lock = Lock()
    
    def get_available_models(self) -> List[Dict[str, Any]]:
        """Get list of available models from configuration."""
        models = []
        for model_key in self.config_manager.list_available_models():
            try:
                model_config = self.config_manager.get_model_config(model_key)
                models.append({
                    "key": model_key,
                    "display_name": model_config.display_name,
                    "company": model_config.company,
                    "api_name": model_config.api_name,
                    "max_tokens": model_config.max_tokens,
                    "temperature": model_config.temperature
                })
            except Exception:
                continue
        return models
    
    def get_available_templates(self) -> Dict[str, List[Dict[str, Any]]]:
        """Get available templates organized by category."""
        templates_by_category: Dict[str, List[Dict[str, Any]]] = {}
        
        if not self.templates_dir.exists():
            return templates_by_category
        
        for category_dir in self.templates_dir.iterdir():
            if not category_dir.is_dir() or category_dir.name.startswith('.'):
                continue
            
            category = category_dir.name
            templates_by_category[category] = []
            
            # Find unique template names (without language suffix)
            template_names = set()
            for template_file in category_dir.glob("*.jsonl"):
                name = template_file.stem
                if name.endswith('_es'):
                    name = name[:-3]
                template_names.add(name)
            
            for name in sorted(template_names):
                # Check available languages
                languages = ["en"]
                if (category_dir / f"{name}_es.jsonl").exists():
                    languages.append("es")
                
                templates_by_category[category].append({
                    "name": name,
                    "category": category,
                    "path": f"{category}/{name}",
                    "languages": languages
                })
        
        return templates_by_category
    
    def create_conversation(self, config: ConversationConfig) -> str:
        """
        Create a new conversation with the given configuration.
        
        Returns the conversation ID.
        """
        # Validate models
        available_models = [m["key"] for m in self.get_available_models()]
        for model in config.models:
            if model not in available_models and model.lower() != "cli":
                raise ValueError(f"Model '{model}' not found")
        
        # Generate unique ID
        conversation_id = f"conv_{uuid.uuid4().hex[:8]}"
        
        # Create state
        state = ConversationState(
            id=conversation_id,
            config=config
        )
        
        with self._lock:
            self.conversations[conversation_id] = state
            self.message_callbacks[conversation_id] = []
        
        return conversation_id
    
    def register_callback(self, conversation_id: str, callback: Callable):
        """Register a callback for message events."""
        with self._lock:
            if conversation_id in self.message_callbacks:
                self.message_callbacks[conversation_id].append(callback)
    
    def unregister_callback(self, conversation_id: str, callback: Callable):
        """Unregister a callback."""
        with self._lock:
            if conversation_id in self.message_callbacks:
                try:
                    self.message_callbacks[conversation_id].remove(callback)
                except ValueError:
                    pass
    
    def _emit_event(self, conversation_id: str, event: Dict[str, Any]):
        """Emit an event to all registered callbacks."""
        callbacks = []
        with self._lock:
            if conversation_id in self.message_callbacks:
                callbacks = self.message_callbacks[conversation_id].copy()
        
        for callback in callbacks:
            try:
                callback(event)
            except Exception as e:
                print(f"Callback error: {e}")
    
    async def run_conversation(self, conversation_id: str):
        """
        Run a conversation asynchronously.
        
        This method should be called in a background task.
        """
        state = self.conversations.get(conversation_id)
        if not state:
            return
        
        state.status = "running"
        state.started_at = datetime.now()
        
        self._emit_event(conversation_id, {
            "type": "status",
            "status": "running",
            "conversation_id": conversation_id
        })
        
        try:
            # Import here to avoid circular imports
            from services.streaming_session import StreamingSession
            
            session = StreamingSession(
                conversation_id=conversation_id,
                config=state.config,
                config_manager=self.config_manager,
                message_callback=lambda msg: self._handle_message(conversation_id, msg),
                state=state
            )
            
            await session.run()
            
            state.status = "completed"
            state.completed_at = datetime.now()
            
            self._emit_event(conversation_id, {
                "type": "status",
                "status": "completed",
                "conversation_id": conversation_id,
                "stats": {
                    "total_turns": state.current_turn,
                    "total_tokens": state.total_tokens,
                    "total_cost": state.total_cost
                }
            })
            
        except Exception as e:
            import traceback
            print(f"[RUNNER] Error in conversation {conversation_id}:")
            traceback.print_exc()
            
            state.status = "error"
            state.error = str(e)
            state.completed_at = datetime.now()
            
            self._emit_event(conversation_id, {
                "type": "error",
                "error": str(e),
                "conversation_id": conversation_id
            })
    
    def _handle_message(self, conversation_id: str, message: Dict[str, Any]):
        """Handle a message from the streaming session."""
        state = self.conversations.get(conversation_id)
        if not state:
            return
        
        if message.get("type") == "message":
            state.messages.append(message)
            state.current_turn = message.get("turn", state.current_turn)
            state.total_tokens += message.get("tokens", 0) or 0
            state.total_cost += message.get("cost", 0) or 0
        
        self._emit_event(conversation_id, message)
    
    def list_conversations(self) -> List[Dict[str, Any]]:
        """List all conversations with their status."""
        result = []
        with self._lock:
            for conv_id, state in self.conversations.items():
                result.append({
                    "id": state.id,
                    "status": state.status,
                    "models": state.config.models,
                    "template": state.config.template,
                    "current_turn": state.current_turn,
                    "max_turns": state.config.max_turns,
                    "total_tokens": state.total_tokens,
                    "total_cost": state.total_cost,
                    "messages_count": len(state.messages)
                })
        return result
    
    def get_conversation_status(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed status of a conversation."""
        state = self.conversations.get(conversation_id)
        if not state:
            return None
        
        return {
            "id": state.id,
            "status": state.status,
            "models": state.config.models,
            "template": state.config.template,
            "current_turn": state.current_turn,
            "max_turns": state.config.max_turns,
            "total_tokens": state.total_tokens,
            "total_cost": state.total_cost,
            "messages_count": len(state.messages)
        }
    
    def get_messages(self, conversation_id: str) -> Optional[List[Dict[str, Any]]]:
        """Get all messages from a conversation."""
        state = self.conversations.get(conversation_id)
        if not state:
            return None
        return state.messages.copy()
    
    def stop_conversation(self, conversation_id: str) -> bool:
        """Stop a running conversation."""
        state = self.conversations.get(conversation_id)
        if not state:
            return False
        
        state.stop_event.set()
        state.status = "stopped"
        
        self._emit_event(conversation_id, {
            "type": "status",
            "status": "stopped",
            "conversation_id": conversation_id
        })
        
        return True
    
    def pause_conversation(self, conversation_id: str) -> bool:
        """Pause a running conversation."""
        state = self.conversations.get(conversation_id)
        if not state or state.status != "running":
            return False
        
        state.pause_event.clear()
        state.status = "paused"
        
        self._emit_event(conversation_id, {
            "type": "status",
            "status": "paused",
            "conversation_id": conversation_id
        })
        
        return True
    
    def resume_conversation(self, conversation_id: str) -> bool:
        """Resume a paused conversation."""
        state = self.conversations.get(conversation_id)
        if not state or state.status != "paused":
            return False
        
        state.pause_event.set()
        state.status = "running"
        
        self._emit_event(conversation_id, {
            "type": "status",
            "status": "running",
            "conversation_id": conversation_id
        })
        
        return True
    
    def export_conversation_to_log(self, conversation_id: str) -> Optional[str]:
        """
        Export an existing conversation from memory to BackroomsLogs.
        
        Returns the path to the saved file, or None if conversation not found.
        """
        from pathlib import Path
        from utils.logger import StructuredLogger
        
        state = self.conversations.get(conversation_id)
        if not state or not state.messages:
            return None
        
        # Get the project root
        project_root = Path(__file__).parent.parent.parent.parent
        logs_dir = project_root / "BackroomsLogs"
        
        # Use the conversation's start time or now
        start_time = state.started_at or datetime.now()
        date_dir = logs_dir / str(start_time.year) / f"{start_time.month:02d}"
        date_dir.mkdir(parents=True, exist_ok=True)
        
        # Generate filename
        models_str = "_".join(m.replace("/", "-") for m in state.config.models)
        template_str = state.config.template.replace("/", "_").replace("\\", "_")
        timestamp = start_time.strftime("%Y%m%d_%H%M%S")
        filename = f"{models_str}_{template_str}_{timestamp}.json"
        
        log_path = date_dir / filename
        
        # Create logger and populate it
        logger = StructuredLogger(
            log_dir=str(logs_dir),
            session_id=conversation_id,
            models=state.config.models,
            template=state.config.template,
            language=state.config.language,
            verbose=False
        )
        logger.set_json_log_path(str(log_path))
        
        # Add all messages as turns
        for msg in state.messages:
            if msg.get("type") == "message":
                logger.log_turn(
                    turn=msg.get("turn", 0),
                    actor=msg.get("actor", "unknown"),
                    model=msg.get("model", "unknown"),
                    response=msg.get("content", ""),
                    tokens_used=msg.get("tokens"),
                    input_tokens=msg.get("input_tokens"),
                    output_tokens=msg.get("output_tokens"),
                    latency_ms=msg.get("latency_ms"),
                    cost=msg.get("cost")
                )
        
        # Save the log
        logger.save_json_log()
        
        print(f"[RUNNER] Exported conversation {conversation_id} to {log_path}")
        return str(log_path)
    
    def export_all_conversations(self) -> List[Dict[str, Any]]:
        """Export all conversations in memory to BackroomsLogs."""
        results = []
        with self._lock:
            for conv_id, state in self.conversations.items():
                if state.messages:  # Only export if there are messages
                    path = self.export_conversation_to_log(conv_id)
                    results.append({
                        "conversation_id": conv_id,
                        "exported": path is not None,
                        "path": path,
                        "messages_count": len(state.messages)
                    })
        return results


# Singleton instance for use across the application
_manager_instance: Optional[ConversationManager] = None


def get_conversation_manager() -> ConversationManager:
    """Get or create the global conversation manager instance."""
    global _manager_instance
    if _manager_instance is None:
        _manager_instance = ConversationManager()
    return _manager_instance
