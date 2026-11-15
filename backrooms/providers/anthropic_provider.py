"""
Anthropic provider implementation for Claude models.

Includes Prompt Caching support for cost and latency reduction,
and robust error handling with exponential backoff retries.
"""

import time
from typing import List, Dict, Optional

import anthropic
from anthropic import (
    APIError,
    RateLimitError,
    APIStatusError,
    APIConnectionError,
    APITimeoutError
)

from backrooms.core.models import ModelResponse, ModelConfig
from backrooms.providers.base import AbstractModelProvider
from backrooms.providers.anthropic_params import (
    adapt_messages_create_kwargs,
    build_create_params,
    extract_assistant_text,
    message_variants_for_refusal,
)


class AnthropicProvider(AbstractModelProvider):
    """
    Provider for Anthropic Claude models.
    
    Features:
    - Prompt Caching support (up to 90% cost reduction, 85% latency reduction)
    - Automatic cache management for system prompts and context
    - Differentiated cost calculation (cache write/read)
    """
    
    def __init__(self, config: ModelConfig, api_key: str, **kwargs):
        """
        Initialize the Anthropic provider.
        
        Args:
            config: Model configuration
            api_key: Anthropic API key
            **kwargs: Additional arguments (enable_caching, max_retries, retry_base_delay)
        """
        super().__init__(config, **kwargs)
        self.client = anthropic.Client(api_key=api_key)
        
        # Prompt caching enabled by default if model supports it
        self.enable_caching = kwargs.get('enable_caching', True)
        self.cache_threshold_messages = 3  # Minimum messages to activate cache
        
        # Retry configuration
        self.max_retries = kwargs.get('max_retries', 5)
        self.retry_base_delay = kwargs.get('retry_base_delay', 1)  # seconds
    
    def generate_response(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None
    ) -> ModelResponse:
        """
        Generate a response using the Anthropic API with Prompt Caching support.
        
        Cache strategy:
        - System prompt: Always cached (repeats every turn)
        - Initial context: Cached when 3+ messages (template prompt)
        - Recent history: Cached in long conversations (10+ messages)
        
        Error handling:
        - 429 (Rate Limit): Exponential backoff retries
        - 500/502/503/504 (Server errors): Exponential backoff
        - 529 (Overloaded): Extended exponential backoff
        - Timeouts: Backoff retries
        - Connection errors: Backoff retries
        
        Args:
            messages: Message history
            system_prompt: System prompt
        
        Returns:
            ModelResponse with Claude's response
        
        Raises:
            Exception: If all retries fail
        """
        message_variants = message_variants_for_refusal(messages)
        last_exception = None

        for variant_index, variant_messages in enumerate(message_variants):
            try_next_variant = False
            api_kwargs = adapt_messages_create_kwargs(
                build_create_params(
                    self.config,
                    variant_messages,
                    system_prompt=system_prompt,
                    enable_caching=self.enable_caching,
                )
            )

            for attempt in range(self.max_retries):
                try:
                    start_time = time.time()
                    message = self.client.messages.create(**api_kwargs)
                    latency_ms = (time.time() - start_time) * 1000

                    text = extract_assistant_text(message.content)
                    if not text.strip():
                        stop_reason = getattr(message, "stop_reason", None)
                        if stop_reason == "refusal" and variant_index < len(message_variants) - 1:
                            try_next_variant = True
                            break
                        if stop_reason == "refusal":
                            raise ValueError(
                                "Anthropic refused to respond (stop_reason=refusal). "
                                "The prompt may trigger safety filters; try a shorter template or different framing."
                            )
                        if stop_reason == "max_tokens":
                            raise ValueError(
                                "Anthropic returned no visible text before max_tokens. "
                                "Increase max_tokens in config.json (thinking models count thinking toward the limit)."
                            )
                        raise ValueError(
                            f"Empty text in Anthropic response (stop_reason={stop_reason})"
                        )

                    input_tokens = message.usage.input_tokens
                    output_tokens = message.usage.output_tokens

                    return ModelResponse(
                        text=text,
                        tokens_used=input_tokens + output_tokens,
                        input_tokens=input_tokens,
                        output_tokens=output_tokens,
                        latency_ms=latency_ms,
                    )

                except RateLimitError as e:
                    last_exception = e
                    wait_time = self._calculate_backoff(attempt, base_delay=2)
                    print(
                        f"[WARN] Rate limit exceeded (attempt {attempt + 1}/{self.max_retries}). "
                        f"Waiting {wait_time:.1f}s..."
                    )
                    if attempt < self.max_retries - 1:
                        time.sleep(wait_time)
                    continue

                except APIStatusError as e:
                    last_exception = e
                    status_code = getattr(e, "status_code", None)
                    if status_code == 529:
                        wait_time = self._calculate_backoff(attempt, base_delay=5)
                        print(
                            f"[WARN] API overloaded (529) (attempt {attempt + 1}/{self.max_retries}). "
                            f"Waiting {wait_time:.1f}s..."
                        )
                    elif status_code in [500, 502, 503, 504]:
                        wait_time = self._calculate_backoff(attempt)
                        print(
                            f"[WARN] Server error ({status_code}) "
                            f"(attempt {attempt + 1}/{self.max_retries}). Waiting {wait_time:.1f}s..."
                        )
                    else:
                        raise
                    if attempt < self.max_retries - 1:
                        time.sleep(wait_time)
                    continue

                except APITimeoutError as e:
                    last_exception = e
                    wait_time = self._calculate_backoff(attempt)
                    print(
                        f"[WARN] API timeout (attempt {attempt + 1}/{self.max_retries}). "
                        f"Waiting {wait_time:.1f}s..."
                    )
                    if attempt < self.max_retries - 1:
                        time.sleep(wait_time)
                    continue

                except APIConnectionError as e:
                    last_exception = e
                    wait_time = self._calculate_backoff(attempt)
                    print(
                        f"[WARN] Connection error (attempt {attempt + 1}/{self.max_retries}). "
                        f"Waiting {wait_time:.1f}s..."
                    )
                    if attempt < self.max_retries - 1:
                        time.sleep(wait_time)
                    continue

                except APIError:
                    raise

                except ValueError:
                    raise

            if try_next_variant:
                continue

        raise RuntimeError(
            f"Anthropic API request failed after {self.max_retries} attempts"
        ) from last_exception
    
    def _calculate_backoff(self, attempt: int, base_delay: float = None) -> float:
        """
        Calculate wait time using exponential backoff with jitter.
        
        Args:
            attempt: Attempt number (0-indexed)
            base_delay: Base delay in seconds (uses self.retry_base_delay if not specified)
        
        Returns:
            Wait time in seconds
        """
        from backrooms.providers.retry_strategy import exponential_backoff
        
        if base_delay is None:
            base_delay = self.retry_base_delay
        
        return exponential_backoff(attempt, base_delay, max_delay=60.0, jitter=True)
    
    def is_available(self) -> bool:
        """Check if the client is initialized."""
        return self.client is not None
    
    @property
    def provider_name(self) -> str:
        return "anthropic"
