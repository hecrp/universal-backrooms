"""
Template loader for conversation initialization.

Loads and processes JSONL template files that define system prompts
and initial conversation contexts for each actor.
"""

import json
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

from backrooms.core.models import ConversationContext, ModelConfig
from backrooms.templates.resolver import TemplatePathResolver
from backrooms.templates.validator import TemplateValidator, TemplateValidationError
from backrooms.templates.aesthetics import (
    AestheticSampler,
    AestheticOverrides,
    substitute_placeholders,
    text_needs_aesthetics,
)


class TemplateLoader:
    """
    Loads and processes JSONL conversation templates.
    
    Templates define the initial structure of conversations, including
    system prompts and initial contexts for each actor.
    
    Uses TemplatePathResolver for path resolution and TemplateValidator
    for structure validation.
    """
    
    def __init__(self, templates_dir: str = "templates", language: str = "en"):
        """
        Initialize the template loader.
        
        Args:
            templates_dir: Directory containing templates
            language: Language code (e.g., "en", "es")
        """
        self.templates_dir = Path(templates_dir)
        self.language = language
        self.resolver = TemplatePathResolver(templates_dir, language)
        self.validator = TemplateValidator()
        
        if not self.templates_dir.exists():
            raise ValueError(f"Templates directory not found: {templates_dir}")
    
    def load(
        self,
        template_name: str,
        model_keys: List[str],
        model_configs: List[ModelConfig],
        seed: Optional[int] = None,
        aesthetic_overrides: Optional[AestheticOverrides] = None,
    ) -> List[ConversationContext]:
        """
        Load a template and create conversation contexts for each actor.
        
        Args:
            template_name: Template name (without .jsonl extension)
            model_keys: List of model identifiers
            model_configs: List of model configurations
            seed: Optional aesthetic seed
            aesthetic_overrides: Optional palette/charset/composition locks
        
        Returns:
            List of ConversationContext, one per actor
        
        Raises:
            FileNotFoundError: If template does not exist
            TemplateValidationError: If template is invalid
        """
        contexts, _ = self.load_with_aesthetics(
            template_name,
            model_keys,
            model_configs,
            seed=seed,
            aesthetic_overrides=aesthetic_overrides,
        )
        return contexts

    def load_with_aesthetics(
        self,
        template_name: str,
        model_keys: List[str],
        model_configs: List[ModelConfig],
        seed: Optional[int] = None,
        aesthetic_overrides: Optional[AestheticOverrides] = None,
    ) -> Tuple[List[ConversationContext], Optional[Dict[str, Any]]]:
        """
        Load a template and return contexts plus sampled aesthetic metadata.
        """
        template_path = self.resolver.resolve(template_name)
        
        if not template_path.exists():
            available = self.list_available_templates()
            raise FileNotFoundError(
                f"Template '{template_name}' not found for language '{self.language}'. "
                f"Available templates: {', '.join(available[:10])}"
                + ("..." if len(available) > 10 else "")
            )
        
        raw_configs = self._load_jsonl(template_path)
        
        self.validator.validate_raw_configs(
            raw_configs,
            expected_actors=len(model_keys),
            template_path=template_path
        )
        
        return self.create_contexts_from_raw(
            raw_configs,
            model_keys,
            model_configs,
            seed=seed,
            aesthetic_overrides=aesthetic_overrides,
        )

    def create_contexts_from_raw(
        self,
        raw_configs: List[Dict[str, Any]],
        model_keys: List[str],
        model_configs: List[ModelConfig],
        seed: Optional[int] = None,
        aesthetic_overrides: Optional[AestheticOverrides] = None,
        language: Optional[str] = None,
    ) -> Tuple[List[ConversationContext], Optional[Dict[str, Any]]]:
        """
        Create conversation contexts from already-parsed JSONL actor configs.

        Used by the session orchestrator and the Anthropic batch executor so
        both paths sample aesthetics the same way.
        """
        format_vars = self._build_format_vars(model_keys, model_configs)
        aesthetic_vars, aesthetic_meta = self._sample_aesthetics(
            raw_configs,
            n_actors=len(model_keys),
            seed=seed,
            overrides=aesthetic_overrides,
            language=language or self.language,
        )
        contexts = self._create_contexts(
            raw_configs,
            model_keys,
            model_configs,
            format_vars,
            aesthetic_vars=aesthetic_vars,
        )
        return contexts, aesthetic_meta
    
    def get_template_path(self, template_name: str, language: Optional[str] = None) -> Path:
        """
        Get the path for a template.
        
        Args:
            template_name: Template name
            language: Language override
        
        Returns:
            Path to the template file
        """
        if language and language != self.language:
            resolver = TemplatePathResolver(str(self.templates_dir), language)
            return resolver.resolve(template_name)
        return self.resolver.resolve(template_name)
    
    def _load_jsonl(self, path: Path) -> List[Dict[str, Any]]:
        """
        Load a JSONL file.
        
        Args:
            path: Path to JSONL file
        
        Returns:
            List of parsed JSON objects
        
        Raises:
            ValueError: If JSON parsing fails
        """
        configs = []
        try:
            with open(path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if line:
                        try:
                            configs.append(json.loads(line))
                        except json.JSONDecodeError as e:
                            raise ValueError(
                                f"Invalid JSON on line {line_num} in {path.name}: {e}"
                            )
        except UnicodeDecodeError as e:
            raise ValueError(f"Encoding error in {path.name}: {e}")
        
        return configs
    
    def _build_format_vars(
        self,
        model_keys: List[str],
        model_configs: List[ModelConfig]
    ) -> Dict[str, str]:
        """
        Build format variables for template string substitution.
        
        Args:
            model_keys: List of model identifiers
            model_configs: List of model configurations
        
        Returns:
            Dictionary of format variables
        """
        format_vars = {}
        
        for i, (model_key, config) in enumerate(zip(model_keys, model_configs)):
            actor_num = i + 1
            
            if model_key.lower() == "cli":
                format_vars[f"lm{actor_num}_company"] = "CLI"
                format_vars[f"lm{actor_num}_actor"] = "CLI"
            else:
                format_vars[f"lm{actor_num}_company"] = config.company
                format_vars[f"lm{actor_num}_actor"] = f"{config.display_name} {actor_num}"
        
        return format_vars
    
    def _sample_aesthetics(
        self,
        raw_configs: List[Dict[str, Any]],
        n_actors: int,
        seed: Optional[int] = None,
        overrides: Optional[AestheticOverrides] = None,
        language: Optional[str] = None,
    ) -> Tuple[List[Dict[str, str]], Optional[Dict[str, Any]]]:
        """Sample aesthetic variables per actor when the template asks for them."""
        spec = self._extract_aesthetics_spec(raw_configs)
        needs = spec is not None or any(
            text_needs_aesthetics(json.dumps(cfg, ensure_ascii=False))
            for cfg in raw_configs
        )
        if not needs:
            return [{} for _ in range(n_actors)], None

        sampler = AestheticSampler(seed=seed, language=language or self.language)
        samples, session_meta = sampler.sample_for_actors(
            spec or {},
            n_actors=n_actors,
            overrides=overrides,
        )
        return [sample.variables for sample in samples], session_meta

    @staticmethod
    def _extract_aesthetics_spec(raw_configs: List[Dict[str, Any]]) -> Optional[Dict[str, Any]]:
        for cfg in raw_configs:
            if isinstance(cfg, dict) and cfg.get("aesthetics"):
                return cfg["aesthetics"]
        return None

    def _create_contexts(
        self,
        raw_configs: List[Dict[str, Any]],
        model_keys: List[str],
        model_configs: List[ModelConfig],
        format_vars: Dict[str, str],
        aesthetic_vars: Optional[List[Dict[str, str]]] = None,
    ) -> List[ConversationContext]:
        """
        Create conversation contexts from raw configurations.
        
        Args:
            raw_configs: Raw template configurations
            model_keys: Model identifiers
            model_configs: Model configurations
            format_vars: Template format variables
            aesthetic_vars: Per-actor aesthetic placeholder values
        
        Returns:
            List of initialized ConversationContext objects
        """
        contexts = []
        aesthetic_vars = aesthetic_vars or [{} for _ in raw_configs]
        
        for i, (raw_config, model_key, config) in enumerate(
            zip(raw_configs, model_keys, model_configs)
        ):
            actor_name = format_vars.get(f"lm{i+1}_actor", f"Actor {i+1}")
            actor_aesthetics = aesthetic_vars[i] if i < len(aesthetic_vars) else {}
            merged_vars = {**format_vars, **actor_aesthetics}
            
            context = self._create_single_context(
                raw_config,
                model_key,
                config,
                actor_name,
                merged_vars
            )
            contexts.append(context)
        
        return contexts
    
    def _create_single_context(
        self,
        raw_config: Dict[str, Any],
        model_key: str,
        model_config: ModelConfig,
        actor_name: str,
        format_vars: Dict[str, str]
    ) -> ConversationContext:
        """
        Create a single ConversationContext from raw configuration.
        
        Args:
            raw_config: Unprocessed template configuration
            model_key: Model identifier
            model_config: Model configuration
            actor_name: Actor name
            format_vars: Format variables for substitution
        
        Returns:
            Initialized ConversationContext
        """
        # Substitute placeholders (actor names, aesthetic materials, etc.)
        system_prompt = raw_config.get("system_prompt", "")
        if system_prompt:
            system_prompt = substitute_placeholders(system_prompt, format_vars)
        
        # Create context
        context = ConversationContext(
            actor_name=actor_name,
            model_key=model_key,
            system_prompt=system_prompt
        )
        
        # Process initial context messages
        initial_messages = raw_config.get("context", [])
        
        # For OpenAI Chat Completions legacy path, inject system in first user message.
        # Responses API / native-system models keep system separate (handled in OpenAIProvider).
        if (
            model_config.company == "openai"
            and system_prompt
            and not self._openai_skip_system_injection(model_config)
        ):
            initial_messages = self._inject_system_prompt_openai(
                initial_messages,
                system_prompt
            )
        
        # Add formatted messages
        for message in initial_messages:
            role = message["role"]
            content = substitute_placeholders(message["content"], format_vars)
            context.add_message(role, content)
        
        return context

    @staticmethod
    def _openai_skip_system_injection(model_config: ModelConfig) -> bool:
        """True when OpenAI model uses native system / Responses API (no <SYSTEM> user injection)."""
        meta = model_config.metadata or {}
        if meta.get("api") == "responses":
            return True
        if meta.get("supports_native_system") is True:
            return True
        return False
    
    def _inject_system_prompt_openai(
        self,
        messages: List[Dict[str, str]],
        system_prompt: str
    ) -> List[Dict[str, str]]:
        """
        Inject system prompt in first user message for OpenAI Chat Completions.

        Legacy path for models that do not use native system / Responses API
        (e.g. GPT-4o).         Skipped when the model uses ``metadata.api == \"responses\"`` or
        ``supports_native_system`` (see ``_openai_skip_system_injection``).
        
        Args:
            messages: Original messages
            system_prompt: System prompt to inject
        
        Returns:
            Modified messages list
        """
        modified = [msg.copy() for msg in messages]
        
        for message in modified:
            if message["role"] == "user":
                message["content"] = (
                    f"<SYSTEM>{system_prompt}</SYSTEM>\n\n"
                    f"{message['content']}"
                )
                return modified
        
        # No user message found, create one
        modified.insert(0, {
            "role": "user",
            "content": f"<SYSTEM>{system_prompt}</SYSTEM>"
        })
        
        return modified
    
    def list_available_templates(self) -> List[str]:
        """
        List all available templates.
        
        Returns:
            List of template names (with category prefix)
        """
        return self.resolver.list_all()
    
    def template_exists(self, template_name: str) -> bool:
        """
        Check if a template exists.
        
        Args:
            template_name: Template name
        
        Returns:
            True if the template exists
        """
        return self.resolver.exists(template_name)
