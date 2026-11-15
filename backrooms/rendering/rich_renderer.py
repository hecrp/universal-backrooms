"""
Rich terminal renderer implementation.

Provides enhanced terminal output using the Rich library with panels,
colors, and formatted tables.
"""

import re
import os
import sys
from typing import Dict, Any

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.table import Table
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

from backrooms.core.models import ModelResponse
from backrooms.rendering.base import AbstractRenderer


class RichRenderer(AbstractRenderer):
    """
    Renderer using Rich for enhanced terminal output.
    
    Features:
    - Bordered panels for responses
    - Colored output
    - Tables for statistics
    - ANSI code pass-through for ASCII art
    """
    
    def __init__(self):
        """Initialize the Rich renderer."""
        if not RICH_AVAILABLE:
            raise ImportError("Rich not installed: pip install rich")
        
        self.console = Console()
        
        self.supports_ansi = (
            sys.stdout.isatty() and 
            os.environ.get('TERM', '').lower() not in ['dumb', 'unknown'] and
            (os.environ.get('COLORTERM') is not None or
             '256' in os.environ.get('TERM', '') or
             'color' in os.environ.get('TERM', ''))
        )
        
        if os.environ.get('FORCE_ANSI', '').lower() in ['1', 'true', 'yes']:
            self.supports_ansi = True
    
    def _fix_ansi_codes(self, text: str) -> str:
        """
        Convert incomplete ANSI codes to complete sequences.
        
        AI models may generate [38;5;213m without the escape character.
        This function detects and corrects these codes.
        
        Args:
            text: Text with potentially incomplete ANSI codes
            
        Returns:
            Text with complete, valid ANSI codes
        """
        pattern = r'(?<!\x1b)(\[[\d;]+m)'
        fixed_text = re.sub(pattern, lambda m: '\x1b' + m.group(1), text)
        
        has_color_codes = bool(re.search(r'\x1b\[[\d;]+m', fixed_text))
        has_reset_at_end = fixed_text.rstrip().endswith('\x1b[0m')
        
        if has_color_codes and not has_reset_at_end:
            fixed_text = fixed_text.rstrip() + '\x1b[0m'
        
        return fixed_text
    
    def render_response(
        self,
        actor: str,
        response: ModelResponse,
        turn: int,
        template: str = None
    ) -> None:
        """Render a response with Rich formatting."""
        metadata_parts = []
        if response.tokens_used:
            metadata_parts.append(f"Tokens: {response.tokens_used:,}")
        if response.cost:
            metadata_parts.append(f"Cost: ${response.cost:.6f}")
        if response.latency_ms:
            metadata_parts.append(f"Latency: {response.latency_ms:.0f}ms")
        
        metadata = " | ".join(metadata_parts) if metadata_parts else ""
        
        supports_ansi_colors = bool(template) and any(
            token in template
            for token in ("gallery", "scenario", "introspective", "hyperstition")
        )
        
        if supports_ansi_colors and self.supports_ansi:
            fixed_text = self._fix_ansi_codes(response.text)
            
            if fixed_text and not fixed_text.rstrip().endswith('\x1b[0m'):
                fixed_text = fixed_text.rstrip() + '\x1b[0m'
            
            sys.stdout.write(f"\n{actor} - Turn {turn}\n")
            sys.stdout.write("-" * 80 + "\n")
            sys.stdout.write(fixed_text + "\n")
            if metadata:
                sys.stdout.write("-" * 80 + "\n")
                sys.stdout.write(f"{metadata}\n")
            sys.stdout.write("-" * 80 + "\n")
            sys.stdout.flush()
        else:
            panel = Panel(
                response.text,
                title=f"[bold cyan]{actor}[/bold cyan] - Turn {turn}",
                subtitle=metadata if metadata else None,
                border_style="blue",
                expand=False
            )
            self.console.print(panel)
    
    def render_session_start(self, session_info: Dict[str, Any]) -> None:
        """Render session start information."""
        models = session_info.get("models", [])
        template = session_info.get("template", "unknown")
        max_turns = session_info.get("max_turns", "unlimited")
        session_id = session_info.get("session_id", "unknown")
        
        if max_turns == float('inf'):
            max_turns = "unlimited"
        
        content = (
            f"[bold green]Session Started[/bold green]\n\n"
            f"Models: {' <-> '.join(models)}\n"
            f"Template: {template}\n"
            f"Max Turns: {max_turns}\n"
            f"Session ID: {session_id}"
            + (
                f"\nAesthetics seed: {session_info['aesthetics_seed']} "
                f"(--seed {session_info['aesthetics_seed']} to replay)"
                if session_info.get("aesthetics_seed") is not None
                else ""
            )
        )
        
        panel = Panel(
            content,
            title="Backrooms",
            border_style="green",
            expand=False
        )
        
        self.console.print(panel)
    
    def render_session_end(self, stats: Dict[str, Any]) -> None:
        """Render session end with statistics."""
        table = Table(title="Session Summary", show_header=True)
        table.add_column("Metric", style="cyan", no_wrap=True)
        table.add_column("Value", style="green")
        
        table.add_row("Total Turns", str(stats.get("total_turns", 0)))
        table.add_row("Total Tokens", f"{stats.get('total_tokens', 0):,}")
        table.add_row("Total Cost", f"${stats.get('total_cost', 0):.4f}")
        table.add_row("Duration", f"{stats.get('duration_seconds', 0):.1f}s")
        
        if "avg_cost_per_turn" in stats:
            table.add_row(
                "Avg Cost/Turn",
                f"${stats['avg_cost_per_turn']:.6f}"
            )
        
        self.console.print(table)
    
    def render_intervention(self, source: str, message: str) -> None:
        """Render a human intervention."""
        panel = Panel(
            message,
            title=f"[bold yellow]Intervention from {source}[/bold yellow]",
            border_style="yellow",
            expand=False
        )
        self.console.print(panel)
    
    def render_error(self, error_type: str, error_message: str) -> None:
        """Render an error message."""
        panel = Panel(
            error_message,
            title=f"[bold red]ERROR: {error_type}[/bold red]",
            border_style="red",
            expand=False
        )
        self.console.print(panel)
    
    def render_phase_indicator(self, phase: int, phase_focus: str) -> None:
        """Render phase indicator for introspective mode."""
        panel = Panel(
            f"[italic]{phase_focus}[/italic]",
            title=f"[bold magenta]Phase {phase}/4[/bold magenta]",
            border_style="magenta",
            expand=False
        )
        self.console.print(panel)
        self.console.print()
