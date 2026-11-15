"""
Conversation runner - high-level orchestration of conversation sessions.

Coordinates all components for running autonomous AI conversations including
model providers, logging, rendering, and interactive mode.
"""

import datetime
import os
from typing import List, Optional, Dict, Any

import dotenv

from backrooms.core.config import ConfigurationManager
from backrooms.orchestration.session import SessionOrchestrator
from backrooms.rendering.base import AbstractRenderer
from backrooms.rendering.rich_renderer import RichRenderer
from backrooms.rendering.basic_renderer import BasicRenderer
from utils.logger import StructuredLogger
from utils.interactive import InteractiveSession

dotenv.load_dotenv(override=False)

try:
    from rich.console import Console
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False


class ConversationRunner:
    """
    High-level runner that coordinates a complete conversation session.
    
    Responsibilities:
    - Configure the environment (config, logger, renderer)
    - Create and manage the SessionOrchestrator
    - Execute the main conversation loop
    - Handle interactive mode
    - Finalize session (save logs, show stats)
    """
    
    def __init__(
        self,
        models: List[str],
        template: str,
        max_turns: int = float('inf'),
        config_path: str = "config.json",
        interactive: bool = False,
        use_rich: bool = True,
        language: str = "en",
        mode: str = "standard",
        output_dir: Optional[str] = None,
        verbose: bool = False,
        quiet: bool = False,
        manual_turns: bool = False,
        seed: Optional[int] = None,
        palette: Optional[str] = None,
        charset: Optional[str] = None,
        composition: Optional[str] = None,
    ):
        """
        Initialize the conversation runner.
        
        Args:
            models: List of model identifiers
            template: Conversation template name
            max_turns: Maximum number of turns
            config_path: Path to configuration file
            interactive: Enable interactive mode
            use_rich: Use Rich terminal UI
            language: Template language code
            mode: Conversation mode ("standard" or "introspective")
            output_dir: Custom output directory for logs
            verbose: Enable verbose logging
            quiet: Minimal output mode
            manual_turns: Require s/n confirmation after each turn
            seed: Aesthetic seed for reproducible material draws
            palette: Lock a named palette
            charset: Lock a named glyph family
            composition: Lock a named composition
        """
        self.models = models
        self.template = template
        self.max_turns = max_turns
        self.language = language
        self.mode = mode
        self.verbose = verbose
        self.quiet = quiet
        self.manual_turns = manual_turns
        self.seed = seed
        self.palette = palette
        self.charset = charset
        self.composition = composition
        
        self.config_manager = ConfigurationManager(config_path)
        
        if use_rich and RICH_AVAILABLE and not quiet:
            self.renderer = RichRenderer()
        else:
            self.renderer = BasicRenderer(quiet=quiet)
        
        self.session_id = self._generate_session_id()
        
        self.logger = StructuredLogger(
            session_id=self.session_id,
            models=models,
            template=template,
            language=language,
            verbose=verbose
        )
        
        if self.mode == "introspective":
            try:
                from backrooms.orchestration.introspective_orchestrator import IntrospectiveOrchestrator
                self.session = IntrospectiveOrchestrator(
                    models=models,
                    config_manager=self.config_manager,
                    renderer=self.renderer,
                    logger=self.logger
                )
            except ImportError as e:
                raise ImportError(
                    f"Introspective mode requires LangGraph: pip install langgraph langchain-core. Error: {e}"
                )
        else:
            from backrooms.templates.aesthetics import AestheticOverrides
            self.session = SessionOrchestrator(
                models=models,
                template=template,
                config_manager=self.config_manager,
                renderer=self.renderer,
                logger=self.logger,
                language=self.language,
                seed=self.seed,
                aesthetic_overrides=AestheticOverrides(
                    seed=self.seed,
                    palette=self.palette,
                    charset=self.charset,
                    composition=self.composition,
                ),
            )
        
        self.interactive_session = None
        if interactive:
            self.interactive_session = InteractiveSession(
                stats_callback=self.logger.get_stats
            )
        
        logs_folder = self._create_log_directory(output_dir)
        self.json_log_path = f"{logs_folder}/{self.session_id}.json"
        self.logger.set_json_log_path(self.json_log_path)
    
    def _generate_session_id(self) -> str:
        """Generate a unique session identifier."""
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        # Replace slashes in template name to avoid path issues
        safe_template = self.template.replace('/', '_')
        return f"{'_'.join(self.models)}_{safe_template}_{timestamp}"
    
    def _create_log_directory(self, custom_dir: Optional[str] = None) -> str:
        """
        Create organized log directory structure.
        
        Structure: BackroomsLogs/YYYY/MM/DD/category/
        
        Args:
            custom_dir: Optional custom base directory
        
        Returns:
            Full path to the log directory
        """
        now = datetime.datetime.now()
        
        category = self.template.replace('_es', '').replace('_en', '')
        if '/' in category:
            category = category.split('/')[-1]
        
        base_dir = custom_dir or "BackroomsLogs"
        log_path = os.path.join(
            base_dir,
            now.strftime("%Y"),
            now.strftime("%m"),
            now.strftime("%d"),
            category
        )
        
        os.makedirs(log_path, exist_ok=True)
        return log_path
    
    def run(self) -> None:
        """
        Execute the complete conversation.
        
        Runs the main loop, handles interrupts, and finalizes the session.
        """
        try:
            if self.interactive_session:
                self.interactive_session.start()
            
            if self.mode == "introspective":
                self._run_introspective()
            else:
                self._run_standard()
            
            self._finalize()
        
        except KeyboardInterrupt:
            self.logger.logger.info("Session interrupted by user")
            self._finalize()
        
        except Exception as e:
            self.logger.log_error("SessionError", str(e))
            self.renderer.render_error("SessionError", str(e))
            self._finalize()
            raise
        
        finally:
            if self.interactive_session:
                self.interactive_session.stop()
    
    def _run_standard(self) -> None:
        """Execute a standard conversation."""
        aesthetics_meta = getattr(self.session, "aesthetics_meta", None)
        if aesthetics_meta:
            self.logger.log_event("aesthetics", aesthetics_meta)
            self.logger.log_data["metadata"]["aesthetics"] = aesthetics_meta
        
        self.renderer.render_session_start({
            "models": self.models,
            "template": self.template,
            "max_turns": self.max_turns,
            "session_id": self.session_id,
            "aesthetics_seed": (aesthetics_meta or {}).get("seed"),
        })
        
        while self.session.turn < self.max_turns and not self.session.should_stop:
            if self.interactive_session:
                if self.interactive_session.should_stop():
                    self.logger.logger.info("Session stopped by user")
                    break
                
                self.interactive_session.wait_if_paused()
                
                intervention = self.interactive_session.get_intervention()
                if intervention:
                    self.session.add_intervention(intervention)
            
            # Manual confirmation mode
            if self.manual_turns and self.session.turn > 0:
                try:
                    response = input(f"\nContinue to turn {self.session.turn + 1}? (y/n): ").strip().lower()
                    if response not in ['y', 'yes', '']:
                        self.logger.logger.info(f"User stopped at turn {self.session.turn}")
                        print("\n[INFO] Session stopped.\n")
                        break
                except (EOFError, KeyboardInterrupt):
                    break
            
            self.session.run_turn()
            self.session.turn += 1
        
        if self.session.turn >= self.max_turns:
            self.logger.logger.info(f"Reached maximum turns ({self.max_turns})")
    
    def _run_introspective(self) -> None:
        """Execute an introspective conversation with LangGraph."""
        self.session.run()
    
    def _finalize(self) -> None:
        """Finalize the session: save logs and display statistics."""
        self.logger.logger.info("Finalizing session")
        self.logger.save_json_log()
        
        stats = self.logger.get_stats()
        self.renderer.render_session_end(stats)
        
        self.logger.logger.info("Session complete")
    
    def get_session_stats(self) -> dict:
        """
        Get current session statistics.
        
        Returns:
            Dictionary with session statistics
        """
        return self.logger.get_stats()
