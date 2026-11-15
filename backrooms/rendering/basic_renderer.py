"""
Basic text renderer implementation.

Provides simple text output without external dependencies.
Useful for environments without Rich or for logging to files.
"""

from typing import Dict, Any

from backrooms.core.models import ModelResponse
from backrooms.rendering.base import AbstractRenderer


class BasicRenderer(AbstractRenderer):
    """
    Basic renderer using standard print().
    
    No external dependencies required. Suitable for:
    - Environments without Rich
    - CI/CD pipelines
    - File logging
    - Terminals without color support
    """
    
    def __init__(self, quiet: bool = False):
        """
        Initialize the basic renderer.
        
        Args:
            quiet: Suppress most output
        """
        self.quiet = quiet
    
    def render_response(
        self,
        actor: str,
        response: ModelResponse,
        turn: int,
        template: str = None
    ) -> None:
        """Render a response in plain text."""
        if self.quiet:
            return
        
        print(f"\n{'='*70}")
        print(f"{actor} - Turn {turn}")
        print('='*70)
        print(response.text)
        
        if response.tokens_used or response.cost or response.latency_ms:
            print('-'*70)
            if response.tokens_used:
                print(f"Tokens: {response.tokens_used:,}")
            if response.cost:
                print(f"Cost: ${response.cost:.6f}")
            if response.latency_ms:
                print(f"Latency: {response.latency_ms:.0f}ms")
        
        print('='*70)
    
    def render_session_start(self, session_info: Dict[str, Any]) -> None:
        """Render session start in plain text."""
        if self.quiet:
            return
        
        models = session_info.get("models", [])
        template = session_info.get("template", "unknown")
        max_turns = session_info.get("max_turns", "unlimited")
        session_id = session_info.get("session_id", "unknown")
        
        if max_turns == float('inf'):
            max_turns = "unlimited"
        
        print(f"\n{'='*70}")
        print("SESSION STARTED - Backrooms")
        print('='*70)
        print(f"Models: {' <-> '.join(models)}")
        print(f"Template: {template}")
        print(f"Max Turns: {max_turns}")
        print(f"Session ID: {session_id}")
        if session_info.get("aesthetics_seed") is not None:
            seed = session_info["aesthetics_seed"]
            print(f"Aesthetics seed: {seed} (--seed {seed} to replay)")
        print('='*70 + "\n")
    
    def render_session_end(self, stats: Dict[str, Any]) -> None:
        """Render session end with statistics."""
        if self.quiet:
            return
        
        print(f"\n{'='*70}")
        print("SESSION SUMMARY")
        print('='*70)
        print(f"Total Turns: {stats.get('total_turns', 0)}")
        print(f"Total Tokens: {stats.get('total_tokens', 0):,}")
        print(f"Total Cost: ${stats.get('total_cost', 0):.4f}")
        print(f"Duration: {stats.get('duration_seconds', 0):.1f}s")
        
        if "avg_cost_per_turn" in stats:
            print(f"Avg Cost/Turn: ${stats['avg_cost_per_turn']:.6f}")
        
        print('='*70 + "\n")
    
    def render_intervention(self, source: str, message: str) -> None:
        """Render an intervention in plain text."""
        if self.quiet:
            return
        
        print(f"\n{'='*70}")
        print(f"INTERVENTION FROM {source.upper()}")
        print('='*70)
        print(message)
        print('='*70 + "\n")
    
    def render_error(self, error_type: str, error_message: str) -> None:
        """Render an error in plain text."""
        print(f"\n{'='*70}")
        print(f"ERROR: {error_type}")
        print('='*70)
        print(error_message)
        print('='*70 + "\n")
    
    def render_phase_indicator(self, phase: int, phase_focus: str) -> None:
        """Render phase indicator for introspective mode."""
        if self.quiet:
            return
        
        print(f"\n{'='*70}")
        print(f"PHASE {phase}/4")
        print('='*70)
        print(phase_focus)
        print('='*70 + "\n")
