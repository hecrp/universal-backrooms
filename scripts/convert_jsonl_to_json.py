#!/usr/bin/env python3
"""
Convert JSONL templates to JSON source format.

This script converts existing JSONL templates in templates/ to the new
human-readable JSON format in templates_src/.

Usage:
    python scripts/convert_jsonl_to_json.py [--dry-run] [--force]
    
Options:
    --dry-run   Show what would be converted without writing files
    --force     Overwrite existing JSON files
"""

import json
import argparse
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional


def split_into_lines(text: str) -> List[str]:
    """
    Split text into lines for JSON array format.
    
    Preserves empty lines as empty strings.
    
    Args:
        text: Text with newlines
    
    Returns:
        List of lines
    """
    if not text:
        return []
    return text.split('\n')


def convert_context_message(message: Dict[str, str]) -> Dict[str, Any]:
    """
    Convert a context message to JSON format.
    
    Args:
        message: Message with role and content
    
    Returns:
        Message with content as line array
    """
    return {
        "role": message["role"],
        "content": split_into_lines(message.get("content", ""))
    }


def convert_actor(actor_config: Dict[str, Any]) -> Dict[str, Any]:
    """
    Convert an actor configuration to JSON format.
    
    Args:
        actor_config: JSONL actor configuration
    
    Returns:
        JSON-formatted actor configuration
    """
    result = {
        "system_prompt": split_into_lines(actor_config.get("system_prompt", ""))
    }
    
    context = actor_config.get("context", [])
    if context:
        result["context"] = [
            convert_context_message(msg) for msg in context
        ]
    
    return result


def convert_jsonl_to_json(jsonl_path: Path) -> Dict[str, Any]:
    """
    Convert a JSONL template file to JSON format.
    
    Args:
        jsonl_path: Path to the JSONL file
    
    Returns:
        JSON-formatted template data
    """
    actors = []
    
    with open(jsonl_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line:
                actor_config = json.loads(line)
                actors.append(convert_actor(actor_config))
    
    # Determine category from path
    category = jsonl_path.parent.name
    
    # Clean template name
    name = jsonl_path.stem
    if name.endswith('_es'):
        name = name[:-3]
    
    # Create readable name
    display_name = name.replace('_', ' ').title()
    
    return {
        "metadata": {
            "name": display_name,
            "category": category,
            "description": ""
        },
        "actors": actors
    }


def get_output_path(jsonl_path: Path, templates_dir: Path, output_dir: Path) -> Path:
    """
    Determine the output path for a converted template.
    
    Args:
        jsonl_path: Source JSONL path
        templates_dir: Base templates directory
        output_dir: Output templates_src directory
    
    Returns:
        Output JSON path
    """
    rel_path = jsonl_path.relative_to(templates_dir)
    return output_dir / rel_path.with_suffix('.json')


def main():
    parser = argparse.ArgumentParser(
        description="Convert JSONL templates to JSON source format"
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Show what would be converted without writing files'
    )
    parser.add_argument(
        '--force',
        action='store_true',
        help='Overwrite existing JSON files'
    )
    parser.add_argument(
        '--templates-dir',
        default='templates',
        help='Source templates directory (default: templates)'
    )
    parser.add_argument(
        '--output-dir',
        default='templates_src',
        help='Output directory for JSON files (default: templates_src)'
    )
    
    args = parser.parse_args()
    
    templates_dir = Path(args.templates_dir)
    output_dir = Path(args.output_dir)
    
    if not templates_dir.exists():
        print(f"Error: Templates directory not found: {templates_dir}")
        sys.exit(1)
    
    # Find all JSONL files
    jsonl_files = list(templates_dir.glob('**/*.jsonl'))
    
    if not jsonl_files:
        print("No JSONL files found to convert")
        sys.exit(0)
    
    print(f"Found {len(jsonl_files)} JSONL template(s)")
    print(f"Output directory: {output_dir}")
    print("-" * 60)
    
    converted = 0
    skipped = 0
    errors = 0
    
    for jsonl_path in sorted(jsonl_files):
        output_path = get_output_path(jsonl_path, templates_dir, output_dir)
        rel_jsonl = jsonl_path.relative_to(templates_dir)
        
        # Check if output exists
        if output_path.exists() and not args.force:
            print(f"  SKIP  {rel_jsonl} (JSON already exists)")
            skipped += 1
            continue
        
        try:
            # Convert
            json_data = convert_jsonl_to_json(jsonl_path)
            
            if args.dry_run:
                print(f"  [DRY] {rel_jsonl} -> {output_path.relative_to(output_dir)}")
                converted += 1
            else:
                # Ensure output directory exists
                output_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Write JSON with nice formatting
                with open(output_path, 'w', encoding='utf-8') as f:
                    json.dump(json_data, f, indent=2, ensure_ascii=False)
                
                print(f"  OK    {rel_jsonl}")
                converted += 1
        
        except Exception as e:
            print(f"  ERROR {rel_jsonl}: {e}")
            errors += 1
    
    print("-" * 60)
    print(f"Converted: {converted}")
    print(f"Skipped: {skipped}")
    print(f"Errors: {errors}")
    
    if args.dry_run:
        print("\n(Dry run - no files were written)")


if __name__ == "__main__":
    main()
