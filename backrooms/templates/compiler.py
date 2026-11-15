"""
Template compiler for JSON to JSONL conversion.

Compiles human-readable JSON templates into the JSONL format used by the
template loader. Supports incremental compilation based on file modification
times for efficient startup.

JSON Source Format:
{
    "metadata": {
        "name": "Template Name",
        "category": "galleries",
        "description": "Optional description"
    },
    "actors": [
        {
            "system_prompt": ["Line 1", "Line 2", ...],
            "context": [
                {"role": "user", "content": ["Line 1", ...]},
                {"role": "assistant", "content": ["Line 1", ...]}
            ]
        }
    ]
}

The system_prompt and content fields can be either:
- A list of strings (joined with newlines)
- A single string (used as-is)
"""

import json
import os
import logging
from pathlib import Path
from typing import Dict, List, Any, Optional, Union

logger = logging.getLogger(__name__)


class TemplateCompiler:
    """
    Compiles JSON source templates to JSONL format.
    
    Features:
    - Incremental compilation (only recompiles changed files)
    - Multi-language support (filename_es.json -> filename_es.jsonl)
    - Preserves directory structure
    - Validates template structure during compilation
    """
    
    def __init__(self, verbose: bool = False):
        """
        Initialize the template compiler.
        
        Args:
            verbose: Enable verbose logging output
        """
        self.verbose = verbose
        self._compiled_count = 0
        self._skipped_count = 0
        self._error_count = 0
    
    def compile_all(
        self,
        source_dir: str = "templates_src",
        output_dir: str = "templates"
    ) -> Dict[str, Any]:
        """
        Compile all JSON templates in source directory to JSONL.
        
        Args:
            source_dir: Directory containing JSON source templates
            output_dir: Directory for compiled JSONL templates
        
        Returns:
            Dictionary with compilation statistics:
            {
                "compiled": int,
                "skipped": int,
                "errors": int,
                "files": [{"source": str, "output": str, "status": str}, ...]
            }
        """
        source_path = Path(source_dir)
        output_path = Path(output_dir)
        
        if not source_path.exists():
            if self.verbose:
                logger.info(f"Source directory '{source_dir}' not found, skipping compilation")
            return {
                "compiled": 0,
                "skipped": 0,
                "errors": 0,
                "files": []
            }
        
        self._compiled_count = 0
        self._skipped_count = 0
        self._error_count = 0
        files_info = []
        
        # Find all JSON files recursively
        json_files = list(source_path.glob("**/*.json"))
        
        if self.verbose and json_files:
            logger.info(f"Found {len(json_files)} JSON template(s) to process")
        
        for json_file in json_files:
            # Compute relative path to preserve directory structure
            rel_path = json_file.relative_to(source_path)
            jsonl_path = output_path / rel_path.with_suffix(".jsonl")
            
            file_info = {
                "source": str(json_file),
                "output": str(jsonl_path),
                "status": "unknown"
            }
            
            try:
                if self.needs_recompilation(json_file, jsonl_path):
                    self.compile_template(json_file, jsonl_path)
                    file_info["status"] = "compiled"
                    self._compiled_count += 1
                    if self.verbose:
                        logger.info(f"Compiled: {rel_path}")
                else:
                    file_info["status"] = "skipped"
                    self._skipped_count += 1
            except Exception as e:
                file_info["status"] = "error"
                file_info["error"] = str(e)
                self._error_count += 1
                logger.error(f"Error compiling {json_file}: {e}")
            
            files_info.append(file_info)
        
        if self.verbose and self._compiled_count > 0:
            logger.info(
                f"Template compilation complete: "
                f"{self._compiled_count} compiled, "
                f"{self._skipped_count} skipped, "
                f"{self._error_count} errors"
            )
        
        return {
            "compiled": self._compiled_count,
            "skipped": self._skipped_count,
            "errors": self._error_count,
            "files": files_info
        }
    
    def compile_template(
        self,
        json_path: Path,
        jsonl_path: Optional[Path] = None
    ) -> Path:
        """
        Compile a single JSON template to JSONL format.
        
        Args:
            json_path: Path to the JSON source file
            jsonl_path: Optional output path (defaults to same name with .jsonl)
        
        Returns:
            Path to the compiled JSONL file
        
        Raises:
            ValueError: If the JSON structure is invalid
            FileNotFoundError: If the source file doesn't exist
        """
        json_path = Path(json_path)
        
        if not json_path.exists():
            raise FileNotFoundError(f"Template source not found: {json_path}")
        
        if jsonl_path is None:
            jsonl_path = json_path.with_suffix(".jsonl")
        else:
            jsonl_path = Path(jsonl_path)
        
        # Load and parse JSON
        with open(json_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        # Validate structure
        self._validate_template(data, json_path)
        
        # Convert to JSONL format
        jsonl_lines = self._convert_to_jsonl(data)
        
        # Ensure output directory exists
        jsonl_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Write JSONL output
        with open(jsonl_path, 'w', encoding='utf-8') as f:
            for line in jsonl_lines:
                f.write(json.dumps(line, ensure_ascii=False) + "\n")
        
        return jsonl_path
    
    def needs_recompilation(self, json_path: Path, jsonl_path: Path) -> bool:
        """
        Check if a template needs recompilation based on modification times.
        
        Args:
            json_path: Path to the JSON source file
            jsonl_path: Path to the compiled JSONL file
        
        Returns:
            True if recompilation is needed
        """
        json_path = Path(json_path)
        jsonl_path = Path(jsonl_path)
        
        # If output doesn't exist, needs compilation
        if not jsonl_path.exists():
            return True
        
        # If source is newer than output, needs recompilation
        json_mtime = json_path.stat().st_mtime
        jsonl_mtime = jsonl_path.stat().st_mtime
        
        return json_mtime > jsonl_mtime
    
    def _validate_template(self, data: Dict[str, Any], source_path: Path) -> None:
        """
        Validate template structure.
        
        Args:
            data: Parsed JSON data
            source_path: Path to source file (for error messages)
        
        Raises:
            ValueError: If validation fails
        """
        if not isinstance(data, dict):
            raise ValueError(f"Template must be a JSON object: {source_path}")
        
        if "actors" not in data:
            raise ValueError(f"Template missing 'actors' field: {source_path}")
        
        actors = data["actors"]
        if not isinstance(actors, list):
            raise ValueError(f"'actors' must be a list: {source_path}")
        
        if len(actors) == 0:
            raise ValueError(f"Template must have at least one actor: {source_path}")
        
        for i, actor in enumerate(actors):
            if not isinstance(actor, dict):
                raise ValueError(f"Actor {i} must be an object: {source_path}")
            
            if "system_prompt" not in actor:
                raise ValueError(
                    f"Actor {i} missing 'system_prompt': {source_path}"
                )
    
    def _convert_to_jsonl(self, data: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Convert JSON template format to JSONL lines.
        
        Args:
            data: Parsed JSON template data
        
        Returns:
            List of dictionaries, one per JSONL line
        """
        lines = []
        
        template_aesthetics = data.get("aesthetics")
        
        for actor in data["actors"]:
            line = {}
            
            # Convert system_prompt
            system_prompt = actor.get("system_prompt", "")
            line["system_prompt"] = self._join_lines(system_prompt)
            
            # Convert context messages
            context = actor.get("context", [])
            if context:
                converted_context = []
                for message in context:
                    converted_message = {
                        "role": message["role"],
                        "content": self._join_lines(message.get("content", ""))
                    }
                    converted_context.append(converted_message)
                line["context"] = converted_context
            
            aesthetics = actor.get("aesthetics", template_aesthetics)
            if aesthetics:
                line["aesthetics"] = aesthetics
            
            lines.append(line)
        
        return lines
    
    def _join_lines(self, value: Union[str, List[str]]) -> str:
        """
        Join a list of strings with newlines, or return string as-is.
        
        Args:
            value: Either a string or list of strings
        
        Returns:
            Single string with lines joined by newlines
        """
        if isinstance(value, list):
            return "\n".join(value)
        return value
    
    def get_stats(self) -> Dict[str, int]:
        """
        Get compilation statistics from the last compile_all run.
        
        Returns:
            Dictionary with compiled, skipped, and error counts
        """
        return {
            "compiled": self._compiled_count,
            "skipped": self._skipped_count,
            "errors": self._error_count
        }


def compile_templates(
    source_dir: str = "templates_src",
    output_dir: str = "templates",
    verbose: bool = False
) -> Dict[str, Any]:
    """
    Convenience function to compile all templates.
    
    Args:
        source_dir: Directory containing JSON source templates
        output_dir: Directory for compiled JSONL templates
        verbose: Enable verbose output
    
    Returns:
        Compilation statistics dictionary
    """
    compiler = TemplateCompiler(verbose=verbose)
    return compiler.compile_all(source_dir, output_dir)
