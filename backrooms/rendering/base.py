"""
Abstract renderer interface.

Defines the contract for all rendering implementations, allowing
different output styles (Rich, basic text, etc.) to be used interchangeably.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any

from backrooms.core.models import ModelResponse


class AbstractRenderer(ABC):
    """
    Abstract base class for conversation renderers.
    
    Implementations handle the visual presentation of conversation turns,
    session information, and events.
    """
    
    @abstractmethod
    def render_response(
        self,
        actor: str,
        response: ModelResponse,
        turn: int,
        template: str = None
    ) -> None:
        """
        Render a model response.
        
        Args:
            actor: Actor identifier
            response: Model response to render
            turn: Current turn number
            template: Template name (for styling hints)
        """
        pass
    
    @abstractmethod
    def render_session_start(self, session_info: Dict[str, Any]) -> None:
        """
        Render session start information.
        
        Args:
            session_info: Dictionary with session details
        """
        pass
    
    @abstractmethod
    def render_session_end(self, stats: Dict[str, Any]) -> None:
        """
        Render session end with statistics.
        
        Args:
            stats: Dictionary with session statistics
        """
        pass
    
    @abstractmethod
    def render_intervention(self, source: str, message: str) -> None:
        """
        Render a human intervention.
        
        Args:
            source: Source of the intervention
            message: Intervention content
        """
        pass
    
    @abstractmethod
    def render_error(self, error_type: str, error_message: str) -> None:
        """
        Render an error message.
        
        Args:
            error_type: Type/category of error
            error_message: Error description
        """
        pass
    
    def render_phase_indicator(self, phase: int, phase_focus: str) -> None:
        """
        Render phase indicator for introspective mode.
        
        Args:
            phase: Current phase number (1-4)
            phase_focus: Description of phase focus
        """
        pass
