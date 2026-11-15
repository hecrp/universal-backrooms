"""
Data models for the backrooms engine.

Provides immutable, typed structures for model responses, configurations,
and conversation contexts.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List


@dataclass(frozen=True)
class ModelResponse:
    """
    Immutable response from a language model.
    
    Attributes:
        text: Generated text content
        tokens_used: Total tokens consumed
        input_tokens: Tokens in the prompt
        output_tokens: Tokens in the response
        latency_ms: Response time in milliseconds
    """
    text: str
    tokens_used: Optional[int] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    latency_ms: Optional[float] = None
    cost: Optional[float] = None
    
    def __repr__(self) -> str:
        tokens = f"tokens={self.tokens_used}" if self.tokens_used else "tokens=N/A"
        latency = f"latency={self.latency_ms:.0f}ms" if self.latency_ms else "latency=N/A"
        return f"ModelResponse({tokens}, {latency})"


@dataclass(frozen=True)
class ModelConfig:
    """
    Immutable configuration for a language model.
    
    Attributes:
        api_name: API identifier for the model
        display_name: Human-readable name
        company: Provider company (anthropic, openai, ollama)
        temperature: Sampling temperature
        max_tokens: Maximum tokens to generate
        cost_per_input_token: Cost per input token in USD
        cost_per_output_token: Cost per output token in USD
        metadata: Additional model-specific configuration
    """
    api_name: str
    display_name: str
    company: str
    temperature: float = 1.0
    max_tokens: int = 1024
    cost_per_input_token: float = 0.0
    cost_per_output_token: float = 0.0
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def __repr__(self) -> str:
        return f"ModelConfig({self.company}/{self.api_name})"


@dataclass
class ConversationContext:
    """
    Mutable conversation state for a single actor.
    
    Maintains the message history and system prompt for one participant
    in a multi-model conversation.
    
    Attributes:
        actor_name: Identifier for this actor (e.g., "lm1", "lm2")
        model_key: Model identifier used by this actor
        system_prompt: System prompt for this actor
        messages: Conversation history
    """
    actor_name: str
    model_key: str
    system_prompt: str
    messages: List[Dict[str, str]] = field(default_factory=list)
    
    def add_message(self, role: str, content: str) -> None:
        """
        Add a message to the conversation history.
        
        Args:
            role: Message role ("user" or "assistant")
            content: Message content
        """
        self.messages.append({"role": role, "content": content})
    
    def get_messages(self) -> List[Dict[str, str]]:
        """
        Get a copy of all messages.
        
        Returns:
            Copy of the message list
        """
        return self.messages.copy()
    
    def clear(self) -> None:
        """Clear all messages from history."""
        self.messages.clear()
