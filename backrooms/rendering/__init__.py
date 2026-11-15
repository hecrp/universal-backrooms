"""
Rendering components for conversation output.

Provides abstract interface and implementations for different output styles.
"""

from backrooms.rendering.base import AbstractRenderer
from backrooms.rendering.rich_renderer import RichRenderer
from backrooms.rendering.basic_renderer import BasicRenderer
from backrooms.rendering.streaming_renderer import StreamingRenderer

__all__ = [
    'AbstractRenderer',
    'RichRenderer',
    'BasicRenderer',
    'StreamingRenderer'
]
