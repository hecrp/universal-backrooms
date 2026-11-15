#!/usr/bin/env python3
"""
Backrooms CLI - Autonomous AI conversation engine.

Run conversations between AI models with configurable templates,
batch execution, and structured logging.

Usage:
    python backrooms.py --lm opus opus --template galleries/love_gallery
    python backrooms.py --batch config.yaml --use-batch-api
    python backrooms.py --list-models
    python backrooms.py --list-templates
"""

import argparse
import os
import sys
import signal
from pathlib import Path

import dotenv
dotenv.load_dotenv(override=False)


def compile_templates_on_startup(verbose: bool = False) -> None:
    """
    Compile JSON templates to JSONL format on startup.
    
    Only recompiles templates that have changed since last compilation.
    Silent by default, logs only when verbose or when errors occur.
    
    Args:
        verbose: Enable verbose output
    """
    from backrooms.templates.compiler import TemplateCompiler
    
    source_dir = Path("templates_src")
    output_dir = Path("templates")
    
    # Skip if no source directory
    if not source_dir.exists():
        return
    
    compiler = TemplateCompiler(verbose=verbose)
    result = compiler.compile_all(str(source_dir), str(output_dir))
    
    # Report errors even in non-verbose mode
    if result["errors"] > 0:
        print(f"[WARN] {result['errors']} template(s) failed to compile")


def get_available_models(config_path: str = "config.json") -> list:
    """Get list of available model identifiers."""
    from backrooms.core.config import ConfigurationManager
    
    try:
        config = ConfigurationManager(config_path)
        models = config.list_available_models()
        models.append("cli")  # CLI is always available
        return sorted(models)
    except Exception:
        return [
            "opus",
            "opus45",
            "opus46",
            "opus47",
            "opus55",
            "sonnet",
            "sonnet55",
            "haiku",
            "haiku55",
            "gpt4o",
            "gpt55",
            "cli",
        ]


def get_available_templates() -> list:
    """Get list of available templates."""
    templates = []
    templates_dir = Path("templates")
    
    if not templates_dir.exists():
        return []
    
    for category_dir in templates_dir.iterdir():
        if category_dir.is_dir() and not category_dir.name.startswith('.'):
            for template_file in category_dir.glob("*.jsonl"):
                if not template_file.name.endswith('_es.jsonl'):
                    name = template_file.stem
                    templates.append(f"{category_dir.name}/{name}")
    
    return sorted(templates)


def list_models(config_path: str) -> None:
    """Display available models with details."""
    from backrooms.core.config import ConfigurationManager
    
    print("\n" + "="*70)
    print("AVAILABLE MODELS")
    print("="*70)
    
    try:
        config = ConfigurationManager(config_path)
        
        for model_key in sorted(config.list_available_models()):
            try:
                model = config.get_model_config(model_key)
                cost_info = ""
                if model.cost_per_input_token > 0:
                    cost_info = f" | ${model.cost_per_input_token*1000:.4f}/1K in"
                print(f"  {model_key:12} {model.company:10} {model.api_name}{cost_info}")
            except Exception as e:
                print(f"  {model_key:12} [error: {e}]")
        
        print("\n  cli          world       World Interface (manual input)")
    
    except Exception as e:
        print(f"[ERROR] Failed to load config: {e}")
    
    print("="*70 + "\n")


def list_templates() -> None:
    """Display available templates organized by category."""
    print("\n" + "="*70)
    print("AVAILABLE TEMPLATES")
    print("="*70)
    
    templates_dir = Path("templates")
    
    if not templates_dir.exists():
        print("[WARN] Templates directory not found")
        print("="*70 + "\n")
        return
    
    for category_dir in sorted(templates_dir.iterdir()):
        if category_dir.is_dir() and not category_dir.name.startswith('.'):
            templates = []
            for template_file in category_dir.glob("*.jsonl"):
                if not template_file.name.endswith('_es.jsonl'):
                    templates.append(template_file.stem)
            
            if templates:
                print(f"\n  {category_dir.name}/")
                for template in sorted(templates):
                    lang_suffix = ""
                    es_path = category_dir / f"{template}_es.jsonl"
                    if es_path.exists():
                        lang_suffix = " [en, es]"
                    else:
                        lang_suffix = " [en]"
                    print(f"    {template}{lang_suffix}")
    
    print("\n" + "="*70)
    print("Usage: --template <category>/<name>")
    print("       --template galleries/love_gallery")
    print("       --template scenarios/cosmic_dialogue")
    print("="*70 + "\n")


def validate_config(args) -> bool:
    """
    Validate configuration without executing.
    
    Returns True if valid, False otherwise.
    """
    from backrooms.core.config import ConfigurationManager
    
    print("\n" + "="*70)
    print("CONFIGURATION VALIDATION")
    print("="*70)
    
    errors = []
    warnings = []
    
    # Check config file
    if not Path(args.config).exists():
        errors.append(f"Config file not found: {args.config}")
    else:
        print(f"[OK] Config file: {args.config}")
    
    # Check models
    try:
        config = ConfigurationManager(args.config)
        for model in args.lm:
            if model.lower() != "cli":
                try:
                    config.get_model_config(model)
                    print(f"[OK] Model: {model}")
                except ValueError as e:
                    errors.append(str(e))
    except Exception as e:
        errors.append(f"Config error: {e}")
    
    # Check template
    if args.template:
        template_path = Path("templates") / f"{args.template}.jsonl"
        if not template_path.exists():
            # Try with language suffix
            template_path = Path("templates") / f"{args.template}_{args.lang}.jsonl"
            if not template_path.exists():
                errors.append(f"Template not found: {args.template}")
            else:
                print(f"[OK] Template: {args.template} ({args.lang})")
        else:
            print(f"[OK] Template: {args.template}")
    
    # Check API keys
    providers_needed = set()
    if errors == []:  # Only check if models are valid
        for model in args.lm:
            if model.lower() == "cli":
                continue
            try:
                model_config = config.get_model_config(model)
                providers_needed.add(model_config.company)
            except:
                pass
    
    for provider in providers_needed:
        if provider == "anthropic":
            if os.getenv("ANTHROPIC_API_KEY"):
                print(f"[OK] ANTHROPIC_API_KEY set")
            else:
                errors.append("ANTHROPIC_API_KEY not set")
        elif provider == "openai":
            if os.getenv("OPENAI_API_KEY"):
                print(f"[OK] OPENAI_API_KEY set")
            else:
                errors.append("OPENAI_API_KEY not set")
        elif provider == "ollama":
            warnings.append("Ollama: ensure server is running on localhost:11434")
    
    # Check batch config if specified
    if args.batch:
        if not Path(args.batch).exists():
            errors.append(f"Batch config not found: {args.batch}")
        else:
            print(f"[OK] Batch config: {args.batch}")
            try:
                from backrooms.orchestration.batch_config import BatchConfig
                if args.batch.endswith('.yaml') or args.batch.endswith('.yml'):
                    batch = BatchConfig.from_yaml(args.batch)
                else:
                    batch = BatchConfig.from_json(args.batch)
                print(f"[OK] Batch: {len(batch.conversations)} conversations configured")
            except Exception as e:
                errors.append(f"Batch config error: {e}")
    
    print("-"*70)
    
    if warnings:
        for w in warnings:
            print(f"[WARN] {w}")
    
    if errors:
        for e in errors:
            print(f"[ERROR] {e}")
        print("-"*70)
        print("VALIDATION FAILED")
        print("="*70 + "\n")
        return False
    
    print("VALIDATION PASSED")
    print("="*70 + "\n")
    return True


def run_batch_mode(
    batch_config_path: str,
    model_config_path: str = "config.json",
    force_batch_api: bool = False,
    background: bool = False,
    pid_file: str = None,
    verbose: bool = False,
    quiet: bool = False
) -> None:
    """Execute batch mode from configuration file."""
    from backrooms.orchestration.batch_config import BatchConfig
    from backrooms.orchestration.batch_runner import BatchRunner
    
    # Load batch configuration
    if batch_config_path.endswith('.yaml') or batch_config_path.endswith('.yml'):
        config = BatchConfig.from_yaml(batch_config_path)
    else:
        config = BatchConfig.from_json(batch_config_path)
    
    if background:
        # Run in background process
        pid = BatchRunner.run_in_background(
            batch_config_path=batch_config_path,
            model_config_path=model_config_path,
            force_batch_api=force_batch_api,
            pid_file=pid_file
        )
        
        print(f"[INFO] Batch started in background")
        print(f"[INFO] Process ID: {pid}")
        if pid_file:
            print(f"[INFO] PID file: {pid_file}")
        print(f"[INFO] Output directory: {config.output_directory}")
        print(f"[INFO] Check logs in the output directory for progress")
        return
    
    # Run in foreground
    runner = BatchRunner(
        config,
        config_path=model_config_path,
        force_batch_api=force_batch_api,
        verbose=verbose,
        quiet=quiet
    )
    runner.run()


def run_conversation(args) -> None:
    """Execute a single conversation session."""
    from backrooms.orchestration.runner import ConversationRunner
    
    runner = ConversationRunner(
        models=args.lm,
        template=args.template,
        max_turns=args.max_turns,
        config_path=args.config,
        interactive=args.interactive,
        use_rich=not args.no_rich,
        language=args.lang,
        mode=args.mode,
        output_dir=args.output_dir,
        verbose=args.verbose,
        quiet=args.quiet,
        manual_turns=args.manual,
        seed=args.seed,
        palette=args.palette,
        charset=args.charset,
        composition=args.composition,
    )
    
    # Handle SIGINT gracefully
    def signal_handler(sig, frame):
        print("\n[INFO] Interrupt received, finalizing...")
        runner._finalize()
        sys.exit(0)
    
    signal.signal(signal.SIGINT, signal_handler)
    
    runner.run()


def create_parser() -> argparse.ArgumentParser:
    """Create the argument parser with all options."""
    parser = argparse.ArgumentParser(
        prog="backrooms",
        description="Backrooms - Autonomous AI conversation engine",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Two Claude Opus models conversing
  python backrooms.py --lm opus opus --template galleries/love_gallery
  
  # Claude Opus 4.7 with 20 turns max
  python backrooms.py --lm opus47 opus47 --template scenarios/cosmic_dialogue --max-turns 20
  
  # Batch mode with Anthropic Batch API (50% discount)
  python backrooms.py --batch batch_config.yaml --use-batch-api
  
  # Batch mode running in background
  python backrooms.py --batch batch_config.yaml --background --pid-file batch.pid
  
  # List available models and templates
  python backrooms.py --list-models
  python backrooms.py --list-templates
  
  # Validate configuration without running
  python backrooms.py --lm opus opus --template galleries/love_gallery --dry-run
  
  # Flux gallery with a reproducible aesthetic seed
  python backrooms.py --lm sonnet55 sonnet55 --template galleries/flux_gallery --seed 42
  
  # List palettes, glyph families, compositions
  python backrooms.py --list-aesthetics
"""
    )
    
    # Model selection
    available_models = get_available_models()
    parser.add_argument(
        "--lm",
        nargs="+",
        default=["opus", "opus"],
        metavar="MODEL",
        help="Models to use (default: opus opus). Examples: opus45, opus46, opus47, opus55, sonnet55, haiku55, sonnet, haiku, gpt4o, gpt55"
    )
    
    # Template selection
    parser.add_argument(
        "--template", "-t",
        default="galleries/love_gallery",
        help="Conversation template (default: galleries/love_gallery)"
    )
    
    parser.add_argument(
        "--lang",
        choices=["en", "es"],
        default="en",
        help="Template language (default: en)"
    )
    
    aesthetics_group = parser.add_argument_group("Aesthetics")
    aesthetics_group.add_argument(
        "--seed",
        type=int,
        default=None,
        help="Aesthetic seed (reproducible palettes, glyphs, compositions)"
    )
    aesthetics_group.add_argument(
        "--palette",
        default=None,
        help="Lock a named palette (see --list-aesthetics)"
    )
    aesthetics_group.add_argument(
        "--charset",
        default=None,
        help="Lock a named glyph family (see --list-aesthetics)"
    )
    aesthetics_group.add_argument(
        "--composition",
        default=None,
        help="Lock a named composition (see --list-aesthetics)"
    )
    
    # Session options
    parser.add_argument(
        "--max-turns",
        type=int,
        default=float('inf'),
        help="Maximum turns (default: unlimited)"
    )
    
    parser.add_argument(
        "--config", "-c",
        default="config.json",
        help="Model configuration file (default: config.json)"
    )
    
    parser.add_argument(
        "--mode",
        choices=["standard", "introspective"],
        default="standard",
        help="Conversation mode (default: standard)"
    )
    
    # Interactive mode
    parser.add_argument(
        "--interactive", "-i",
        action="store_true",
        help="Enable interactive mode (pause, intervene, stats)"
    )
    
    parser.add_argument(
        "--step",
        action="store_true",
        help="Start in step-by-step mode (advance with 'n' command)"
    )
    
    parser.add_argument(
        "--manual", "-m",
        action="store_true",
        help="Manual turn confirmation (s/n prompt after each turn)"
    )
    
    # Rendering
    parser.add_argument(
        "--no-rich",
        action="store_true",
        help="Disable Rich terminal UI, use plain text"
    )
    
    # Batch mode
    batch_group = parser.add_argument_group("Batch Mode")
    batch_group.add_argument(
        "--batch", "-b",
        metavar="FILE",
        help="Batch configuration file (YAML/JSON)"
    )
    
    batch_group.add_argument(
        "--use-batch-api",
        action="store_true",
        help="Force Anthropic Batch API (50%% discount, async processing)"
    )
    
    batch_group.add_argument(
        "--background", "-bg",
        action="store_true",
        help="Run batch in background (detached process)"
    )
    
    batch_group.add_argument(
        "--pid-file",
        metavar="FILE",
        help="Write background process ID to file"
    )
    
    # Output options
    output_group = parser.add_argument_group("Output")
    output_group.add_argument(
        "--output-dir", "-o",
        metavar="DIR",
        help="Custom output directory for logs"
    )
    
    output_group.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="Verbose output"
    )
    
    output_group.add_argument(
        "--quiet", "-q",
        action="store_true",
        help="Minimal output (errors only)"
    )
    
    # Utility commands
    util_group = parser.add_argument_group("Utilities")
    util_group.add_argument(
        "--list-models",
        action="store_true",
        help="List available models"
    )
    
    util_group.add_argument(
        "--list-templates",
        action="store_true",
        help="List available templates"
    )
    
    util_group.add_argument(
        "--list-aesthetics",
        action="store_true",
        help="List palettes, glyph families, compositions, and constraints"
    )
    
    util_group.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate configuration without executing"
    )
    
    return parser


def main():
    """Main entry point."""
    parser = create_parser()
    args = parser.parse_args()
    
    # Compile templates from JSON sources (if any exist)
    compile_templates_on_startup(verbose=getattr(args, 'verbose', False))
    
    # Handle utility commands first
    if args.list_models:
        list_models(args.config)
        return
    
    if args.list_templates:
        list_templates()
        return
    
    if getattr(args, "list_aesthetics", False):
        from backrooms.templates.aesthetics import AestheticSampler, format_catalog
        print(format_catalog(AestheticSampler().list_catalog()))
        return
    
    if args.dry_run:
        valid = validate_config(args)
        sys.exit(0 if valid else 1)
    
    # Validate conflicting options
    if args.verbose and args.quiet:
        parser.error("Cannot use --verbose and --quiet together")
    
    if args.background and not args.batch:
        parser.error("--background requires --batch")
    
    if args.pid_file and not args.background:
        parser.error("--pid-file requires --background")
    
    # Execute batch or single conversation
    if args.batch:
        run_batch_mode(
            batch_config_path=args.batch,
            model_config_path=args.config,
            force_batch_api=args.use_batch_api,
            background=args.background,
            pid_file=args.pid_file,
            verbose=args.verbose,
            quiet=args.quiet
        )
    else:
        # Enable step mode if requested
        if args.step:
            args.interactive = True
        
        run_conversation(args)


if __name__ == "__main__":
    main()
