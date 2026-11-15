"""
Conversation template management.

Provides template loading, compilation, and validation for
multi-actor conversation initialization.
"""

from backrooms.templates.loader import TemplateLoader
from backrooms.templates.compiler import TemplateCompiler, compile_templates
from backrooms.templates.resolver import TemplatePathResolver
from backrooms.templates.validator import TemplateValidator, TemplateValidationError
from backrooms.templates.aesthetics import (
    AestheticSampler,
    AestheticOverrides,
    SampledAesthetics,
    substitute_placeholders,
    format_catalog,
)

__all__ = [
    "TemplateLoader",
    "TemplateCompiler",
    "compile_templates",
    "TemplatePathResolver",
    "TemplateValidator",
    "TemplateValidationError",
    "AestheticSampler",
    "AestheticOverrides",
    "SampledAesthetics",
    "substitute_placeholders",
    "format_catalog",
]
