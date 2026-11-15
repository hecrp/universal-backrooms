"""
Template path resolution.

Handles finding template files across the templates directory structure,
supporting language variants and recursive search.
"""

from pathlib import Path
from typing import Optional, List


class TemplatePathResolver:
    """
    Resolves template names to file paths.
    
    Handles:
    - Language-specific templates (name_es.jsonl)
    - Recursive directory search
    - Explicit relative paths (category/name)
    """
    
    def __init__(self, templates_dir: str = "templates", language: str = "en"):
        """
        Initialize the path resolver.
        
        Args:
            templates_dir: Base directory for templates
            language: Language code for localized templates
        """
        self.templates_dir = Path(templates_dir)
        self.language = language
    
    def resolve(self, template_name: str) -> Path:
        """
        Resolve a template name to a file path.
        
        Search order:
        1. Localized version if language != "en"
        2. Default (English) version
        
        Args:
            template_name: Template name or relative path (e.g., "galleries/color_gallery")
        
        Returns:
            Path to the template file
        
        Note:
            Returns the path even if file doesn't exist.
            Caller should check existence.
        """
        if "/" in template_name:
            return self._resolve_explicit_path(template_name)
        return self._resolve_recursive(template_name)
    
    def _resolve_explicit_path(self, template_name: str) -> Path:
        """
        Resolve an explicit relative path (contains /).
        
        Args:
            template_name: Path like "galleries/color_gallery"
        
        Returns:
            Full path to template file
        """
        # Try localized version first
        if self.language != "en":
            localized = self.templates_dir / f"{template_name}_{self.language}.jsonl"
            if localized.exists():
                return localized
        
        # Fall back to default
        return self.templates_dir / f"{template_name}.jsonl"
    
    def _resolve_recursive(self, template_name: str) -> Path:
        """
        Search recursively for a template by name.
        
        Args:
            template_name: Template name without path
        
        Returns:
            Path to first matching template
        """
        # Try localized version first
        if self.language != "en":
            pattern = f"**/{template_name}_{self.language}.jsonl"
            matches = list(self.templates_dir.glob(pattern))
            if matches:
                return matches[0]
        
        # Try default version
        pattern = f"**/{template_name}.jsonl"
        matches = list(self.templates_dir.glob(pattern))
        if matches:
            return matches[0]
        
        # Fallback to root directory
        if self.language != "en":
            localized = self.templates_dir / f"{template_name}_{self.language}.jsonl"
            if localized.exists():
                return localized
        
        return self.templates_dir / f"{template_name}.jsonl"
    
    def exists(self, template_name: str) -> bool:
        """
        Check if a template exists.
        
        Args:
            template_name: Template name or relative path
        
        Returns:
            True if the template file exists
        """
        return self.resolve(template_name).exists()
    
    def list_all(self) -> List[str]:
        """
        List all available template names.
        
        Returns base names only (without language suffixes).
        
        Returns:
            Sorted list of template names with category prefix
        """
        templates = set()
        
        if not self.templates_dir.exists():
            return []
        
        for file in self.templates_dir.glob("**/*.jsonl"):
            # Get relative path from templates dir
            rel_path = file.relative_to(self.templates_dir)
            
            # Remove language suffix and extension
            name = file.stem
            if name.endswith("_es"):
                name = name[:-3]
            elif name.endswith("_en"):
                name = name[:-3]
            
            # Include category in name
            if len(rel_path.parts) > 1:
                category = rel_path.parts[0]
                templates.add(f"{category}/{name}")
            else:
                templates.add(name)
        
        return sorted(templates)
    
    def list_by_category(self) -> dict:
        """
        List templates organized by category.
        
        Returns:
            Dictionary mapping category names to template lists
        """
        categories = {}
        
        if not self.templates_dir.exists():
            return categories
        
        for category_dir in self.templates_dir.iterdir():
            if category_dir.is_dir() and not category_dir.name.startswith('.'):
                templates = []
                
                for file in category_dir.glob("*.jsonl"):
                    name = file.stem
                    # Skip language variants
                    if name.endswith("_es") or name.endswith("_en"):
                        continue
                    
                    # Check for language availability
                    has_es = (category_dir / f"{name}_es.jsonl").exists()
                    templates.append({
                        "name": name,
                        "languages": ["en", "es"] if has_es else ["en"]
                    })
                
                if templates:
                    categories[category_dir.name] = sorted(
                        templates,
                        key=lambda x: x["name"]
                    )
        
        return categories
    
    def get_language_variants(self, template_name: str) -> List[str]:
        """
        Get available language variants for a template.
        
        Args:
            template_name: Template name or path
        
        Returns:
            List of available language codes
        """
        languages = []
        
        base_path = self.resolve(template_name)
        if not base_path.exists():
            return languages
        
        # Check for English (default)
        languages.append("en")
        
        # Check for Spanish
        base_stem = base_path.stem
        if base_stem.endswith("_es"):
            base_stem = base_stem[:-3]
        
        es_path = base_path.parent / f"{base_stem}_es.jsonl"
        if es_path.exists():
            languages.append("es")
        
        return languages
