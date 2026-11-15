"""
Interactive session management for CLI.

Provides pause, resume, intervention, and step-by-step execution
capabilities for conversation sessions.
"""

import threading
import queue
import sys
from typing import Optional, Callable
from enum import Enum


class SessionCommand(Enum):
    """Available commands in interactive mode."""
    CONTINUE = "continue"
    PAUSE = "pause"
    NEXT = "next"
    STEP = "step"
    INTERVENE = "intervene"
    STATS = "stats"
    QUIT = "quit"
    HELP = "help"


class InteractiveSession:
    """
    Manages an interactive conversation session.
    
    Allows users to pause, resume, step through turns, inject interventions,
    view statistics, and stop the conversation on demand.
    """
    
    def __init__(
        self,
        stats_callback: Optional[Callable] = None,
        step_mode: bool = False
    ):
        """
        Initialize the interactive session.
        
        Args:
            stats_callback: Function to call for statistics
            step_mode: Start in step-by-step mode
        """
        self.paused = False
        self.should_quit = False
        self.intervention_queue = queue.Queue()
        self.stats_callback = stats_callback
        self.input_thread = None
        self.running = False
        
        self.step_mode = step_mode
        self.can_advance = not step_mode
        self.step_lock = threading.Lock()
    
    def start(self) -> None:
        """Start the input handling thread."""
        self.running = True
        self.input_thread = threading.Thread(target=self._input_loop, daemon=True)
        self.input_thread.start()
        self._show_help()
    
    def stop(self) -> None:
        """Stop the interactive session."""
        self.running = False
    
    def _show_help(self) -> None:
        """Display available commands."""
        print("\n" + "="*60)
        if self.step_mode:
            print("STEP MODE ACTIVE")
        else:
            print("INTERACTIVE MODE ACTIVE")
        print("="*60)
        print("Commands:")
        if self.step_mode:
            print("  n, next, step - Advance one turn")
            print("  c, continue   - Exit step mode, continue automatically")
        else:
            print("  p, pause      - Pause the conversation")
            print("  c, continue   - Continue the conversation")
            print("  n, next, step - Enable step mode")
        print("  i, intervene <message> - Inject a message")
        print("  s, stats      - Show current statistics")
        print("  q, quit       - Stop the conversation")
        print("  h, help       - Show this help")
        print("="*60 + "\n")
        
        if self.step_mode:
            print("Step mode: type 'n' or 'next' to advance each turn.\n")
    
    def _input_loop(self) -> None:
        """Input handling loop running in separate thread."""
        while self.running:
            try:
                if sys.stdin.isatty():
                    user_input = input().strip()
                    if user_input:
                        self._process_command(user_input)
            except EOFError:
                break
            except Exception as e:
                print(f"[ERROR] Input error: {e}")
    
    def _process_command(self, command: str) -> None:
        """Process a user command."""
        parts = command.split(maxsplit=1)
        cmd = parts[0].lower()
        args = parts[1] if len(parts) > 1 else ""
        
        if cmd in ['p', 'pause']:
            if self.step_mode:
                print("\n[WARN] Already in step mode. Use 'n' or 'next' to advance.\n")
            else:
                self.paused = True
                print("\n[INFO] Conversation PAUSED. Type 'c' to continue.\n")
        
        elif cmd in ['c', 'continue']:
            with self.step_lock:
                if self.step_mode:
                    self.step_mode = False
                    self.can_advance = True
                    print("\n[INFO] Exiting step mode. Continuing automatically.\n")
                elif self.paused:
                    self.paused = False
                    print("\n[INFO] Conversation RESUMED.\n")
                else:
                    print("\n[WARN] Conversation is not paused.\n")
        
        elif cmd in ['n', 'next', 'step']:
            with self.step_lock:
                if not self.step_mode:
                    self.step_mode = True
                    self.can_advance = True
                    print("\n[INFO] Step mode ACTIVATED.\n")
                else:
                    self.can_advance = True
                    print("\n[INFO] Advancing one turn...\n")
        
        elif cmd in ['i', 'intervene']:
            if not args:
                print("\n[WARN] Usage: intervene <message>\n")
            else:
                self.intervention_queue.put(args)
                print(f"\n[INFO] Intervention queued: '{args}'\n")
        
        elif cmd in ['s', 'stats']:
            if self.stats_callback:
                stats = self.stats_callback()
                self._show_stats(stats)
            else:
                print("\n[WARN] Statistics not available.\n")
        
        elif cmd in ['q', 'quit']:
            self.should_quit = True
            print("\n[INFO] Stopping conversation...\n")
        
        elif cmd in ['h', 'help']:
            self._show_help()
        
        else:
            print(f"\n[WARN] Unknown command: '{cmd}'. Type 'help' for commands.\n")
    
    def _show_stats(self, stats: dict) -> None:
        """Display session statistics."""
        print("\n" + "="*60)
        print("SESSION STATISTICS")
        print("="*60)
        print(f"Session ID: {stats.get('session_id', 'N/A')}")
        print(f"Duration: {stats.get('duration_seconds', 0):.1f}s")
        print(f"Total Turns: {stats.get('total_turns', 0)}")
        print(f"Total Tokens: {stats.get('total_tokens', 0):,}")
        print(f"Total Cost: ${stats.get('total_cost', 0):.4f}")
        print(f"Avg Cost/Turn: ${stats.get('avg_cost_per_turn', 0):.6f}")
        print("="*60 + "\n")
    
    def wait_if_paused(self) -> None:
        """Block while the session is paused."""
        while self.paused and not self.should_quit:
            threading.Event().wait(0.1)
    
    def wait_for_advance(self) -> None:
        """
        Wait for permission to advance in step mode.
        
        Blocks until the user issues a 'next' command.
        """
        if not self.step_mode:
            return
        
        while not self.can_advance and not self.should_quit:
            threading.Event().wait(0.1)
        
        with self.step_lock:
            self.can_advance = False
    
    def get_intervention(self) -> Optional[str]:
        """
        Get a pending intervention if any.
        
        Returns:
            Intervention message or None
        """
        try:
            return self.intervention_queue.get_nowait()
        except queue.Empty:
            return None
    
    def should_stop(self) -> bool:
        """Check if the session should terminate."""
        return self.should_quit
