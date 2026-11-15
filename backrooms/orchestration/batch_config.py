"""
Batch configuration - data structures for batch execution.

Provides configuration loading and validation for batch mode execution
from JSON and YAML files.
"""

from dataclasses import dataclass, field
from typing import List, Dict, Optional, Any
import json
import yaml


@dataclass
class ConversationConfig:
    """
    Configuration for a single conversation in a batch.
    
    Attributes:
        id: Unique identifier for this conversation
        models: List of model identifiers
        template: Template name
        max_turns: Maximum number of turns
        language: Template language code
        description: Human-readable description
        mode: Conversation mode ("standard" or "introspective")
        interactive: Enable interactive mode (ignored in batch)
        use_rich: Use Rich rendering (ignored in batch)
        seed: Aesthetic seed for reproducible material draws
        palette: Lock a named palette
        charset: Lock a named glyph family
        composition: Lock a named composition
        aesthetics: Nested aesthetic locks (palette/charset/composition)
    """
    id: str
    models: List[str]
    template: str
    max_turns: int = 50
    language: str = "en"
    description: str = ""
    mode: str = "standard"
    interactive: bool = False
    use_rich: bool = True
    seed: Optional[int] = None
    palette: Optional[str] = None
    charset: Optional[str] = None
    composition: Optional[str] = None
    aesthetics: Optional[Dict[str, Any]] = None

    def aesthetic_locks(self):
        """Resolve seed/palette/charset/composition from top-level or nested aesthetics."""
        nested = self.aesthetics or {}
        seed = self.seed if self.seed is not None else nested.get("seed")
        if seed is not None:
            seed = int(seed)
        return {
            "seed": seed,
            "palette": self.palette or nested.get("palette"),
            "charset": self.charset or nested.get("charset"),
            "composition": self.composition or nested.get("composition"),
        }


@dataclass
class BatchConfig:
    """
    Configuration for a complete batch execution.
    
    Attributes:
        parallel_limit: Maximum concurrent conversations
        description: Batch description
        output_directory: Base directory for logs
        retry_on_error: Retry failed conversations
        max_retries: Maximum retry attempts
        conversations: List of conversation configurations
    """
    parallel_limit: int = 5
    description: str = ""
    output_directory: str = "BackroomsLogs/batch"
    retry_on_error: bool = True
    max_retries: int = 3
    conversations: List[ConversationConfig] = field(default_factory=list)
    
    @classmethod
    def from_json(cls, file_path: str) -> 'BatchConfig':
        """
        Load batch configuration from a JSON file.
        
        Args:
            file_path: Path to the JSON file
        
        Returns:
            BatchConfig instance
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        return cls._from_dict(data)
    
    @classmethod
    def from_yaml(cls, file_path: str) -> 'BatchConfig':
        """
        Load batch configuration from a YAML file.
        
        Args:
            file_path: Path to the YAML file
        
        Returns:
            BatchConfig instance
        """
        with open(file_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        return cls._from_dict(data)
    
    @classmethod
    def _from_dict(cls, data: Dict) -> 'BatchConfig':
        """Convert dictionary to BatchConfig."""
        batch_data = data.get("batch_config", {})
        conversations_data = data.get("conversations", [])
        
        conversations = [
            ConversationConfig(**conv) 
            for conv in conversations_data
        ]
        
        return cls(
            parallel_limit=batch_data.get("parallel_limit", 5),
            description=batch_data.get("description", ""),
            output_directory=batch_data.get("output_directory", "BackroomsLogs/batch"),
            retry_on_error=batch_data.get("retry_on_error", True),
            max_retries=batch_data.get("max_retries", 3),
            conversations=conversations
        )
