"""
OpenAI provider implementation for GPT models.

Handles Chat Completions (GPT-4o, O1, etc.) and Responses API (e.g. GPT-5.5)
with retries and exponential backoff.
"""

import time
from typing import Any, Dict, List, Optional, Tuple

import openai
from openai import (
    APIError,
    RateLimitError,
    APIConnectionError,
    APITimeoutError,
    InternalServerError,
)

from backrooms.core.models import ModelResponse, ModelConfig
from backrooms.providers.base import AbstractModelProvider
from backrooms.providers.retry_strategy import exponential_backoff


class OpenAIProvider(AbstractModelProvider):
    """
    Provider for OpenAI GPT models.

    - Chat Completions: GPT-4o, O1, etc.
    - Responses API: when ``ModelConfig.metadata["api"] == "responses"`` (e.g. gpt55).
    """

    # O1 models don't support temperature parameter on Chat Completions
    O1_MODELS = {"o1-preview", "o1-mini"}

    def __init__(self, config: ModelConfig, api_key: str, **kwargs):
        """
        Initialize the OpenAI provider.

        Args:
            config: Model configuration
            api_key: OpenAI API key
            **kwargs: Additional arguments (max_retries, retry_base_delay)
        """
        super().__init__(config, **kwargs)
        self.client = openai.OpenAI(api_key=api_key)

        self.max_retries = kwargs.get("max_retries", 5)
        self.retry_base_delay = kwargs.get("retry_base_delay", 1.0)

    def _uses_responses_api(self) -> bool:
        return (self.config.metadata or {}).get("api") == "responses"

    def generate_response(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
    ) -> ModelResponse:
        """
        Generate a response using OpenAI (Chat Completions or Responses API).

        Args:
            messages: Message history (user/assistant; system may be separate)
            system_prompt: System prompt (O1: injected in user; Responses: native input)

        Returns:
            ModelResponse with generated text and usage metadata.
        """
        if self._uses_responses_api():
            return self._generate_response_responses(messages, system_prompt)
        return self._generate_response_chat_completions(messages, system_prompt)

    def _generate_response_chat_completions(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
    ) -> ModelResponse:
        """Chat Completions path (legacy GPT-4o, O1, etc.)."""
        prepared_messages = messages.copy()

        if self.config.api_name in self.O1_MODELS and system_prompt:
            prepared_messages = self._inject_system_prompt(prepared_messages, system_prompt)

        api_kwargs: Dict[str, Any] = {
            "model": self.config.api_name,
            "messages": prepared_messages,
            "max_tokens": self.config.max_tokens,
        }

        if self.config.api_name not in self.O1_MODELS:
            api_kwargs["temperature"] = self.config.temperature

        last_exception: Optional[BaseException] = None

        for attempt in range(self.max_retries):
            try:
                start_time = time.time()
                response = self.client.chat.completions.create(**api_kwargs)
                latency_ms = (time.time() - start_time) * 1000

                if not response.choices:
                    raise ValueError("Empty response from OpenAI API")

                usage = response.usage
                input_tokens = usage.prompt_tokens
                output_tokens = usage.completion_tokens

                return ModelResponse(
                    text=response.choices[0].message.content or "",
                    tokens_used=input_tokens + output_tokens,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    latency_ms=latency_ms,
                )

            except RateLimitError as e:
                last_exception = e
                wait_time = exponential_backoff(attempt, base_delay=2.0, max_delay=60.0)
                print(
                    f"[WARN] Rate limit exceeded (attempt {attempt + 1}/{self.max_retries}). "
                    f"Waiting {wait_time:.1f}s..."
                )
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                continue

            except InternalServerError as e:
                last_exception = e
                wait_time = exponential_backoff(attempt, self.retry_base_delay)
                print(
                    f"[WARN] Server error (attempt {attempt + 1}/{self.max_retries}). "
                    f"Waiting {wait_time:.1f}s..."
                )
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                continue

            except APITimeoutError as e:
                last_exception = e
                wait_time = exponential_backoff(attempt, self.retry_base_delay)
                print(
                    f"[WARN] API timeout (attempt {attempt + 1}/{self.max_retries}). "
                    f"Waiting {wait_time:.1f}s..."
                )
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                continue

            except APIConnectionError as e:
                last_exception = e
                wait_time = exponential_backoff(attempt, self.retry_base_delay)
                print(
                    f"[WARN] Connection error (attempt {attempt + 1}/{self.max_retries}). "
                    f"Waiting {wait_time:.1f}s..."
                )
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                continue

            except APIError:
                raise

            except Exception:
                raise

        raise RuntimeError(
            f"OpenAI API request failed after {self.max_retries} attempts"
        ) from last_exception

    def _generate_response_responses(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None,
    ) -> ModelResponse:
        """Responses API path (e.g. GPT-5.5 with reasoning)."""
        if not hasattr(self.client, "responses"):
            raise RuntimeError(
                "OpenAI SDK does not expose the Responses API (client.responses). "
                "Upgrade the `openai` package to a recent release (see requirements.txt)."
            )

        prepared_input = self._build_responses_input(messages, system_prompt)
        meta = self.config.metadata or {}
        effort = meta.get("reasoning_effort", "medium")
        reasoning: Dict[str, Any] = {"effort": effort}

        api_kwargs: Dict[str, Any] = {
            "model": self.config.api_name,
            "input": prepared_input,
            "max_output_tokens": self.config.max_tokens,
            "reasoning": reasoning,
        }

        if meta.get("use_chat_temperature") and self.config.temperature is not None:
            api_kwargs["temperature"] = self.config.temperature

        last_exception: Optional[BaseException] = None

        for attempt in range(self.max_retries):
            try:
                start_time = time.time()
                response = self.client.responses.create(**api_kwargs)
                latency_ms = (time.time() - start_time) * 1000

                text = self._extract_responses_text(response)
                input_tokens, output_tokens, total_tokens = self._extract_responses_usage(
                    response
                )

                if not text and getattr(response, "status", None) == "incomplete":
                    inc = getattr(response, "incomplete_details", None)
                    reason = getattr(inc, "reason", None) if inc is not None else None
                    raise ValueError(
                        f"Incomplete Responses API result (reason={reason!r}); "
                        "consider increasing max_tokens for this model in config.json."
                    )

                tokens_used = total_tokens
                if tokens_used is None and input_tokens is not None and output_tokens is not None:
                    tokens_used = input_tokens + output_tokens

                return ModelResponse(
                    text=text,
                    tokens_used=tokens_used,
                    input_tokens=input_tokens,
                    output_tokens=output_tokens,
                    latency_ms=latency_ms,
                )

            except RateLimitError as e:
                last_exception = e
                wait_time = exponential_backoff(attempt, base_delay=2.0, max_delay=60.0)
                print(
                    f"[WARN] Rate limit exceeded (attempt {attempt + 1}/{self.max_retries}). "
                    f"Waiting {wait_time:.1f}s..."
                )
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                continue

            except InternalServerError as e:
                last_exception = e
                wait_time = exponential_backoff(attempt, self.retry_base_delay)
                print(
                    f"[WARN] Server error (attempt {attempt + 1}/{self.max_retries}). "
                    f"Waiting {wait_time:.1f}s..."
                )
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                continue

            except APITimeoutError as e:
                last_exception = e
                wait_time = exponential_backoff(attempt, self.retry_base_delay)
                print(
                    f"[WARN] API timeout (attempt {attempt + 1}/{self.max_retries}). "
                    f"Waiting {wait_time:.1f}s..."
                )
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                continue

            except APIConnectionError as e:
                last_exception = e
                wait_time = exponential_backoff(attempt, self.retry_base_delay)
                print(
                    f"[WARN] Connection error (attempt {attempt + 1}/{self.max_retries}). "
                    f"Waiting {wait_time:.1f}s..."
                )
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                continue

            except APIError:
                raise

            except Exception:
                raise

        raise RuntimeError(
            f"OpenAI Responses API request failed after {self.max_retries} attempts"
        ) from last_exception

    @staticmethod
    def _build_responses_input(
        messages: List[Dict[str, str]],
        system_prompt: Optional[str],
    ) -> List[Dict[str, str]]:
        """Build Responses API `input` list with optional leading system message."""
        out: List[Dict[str, str]] = []
        if system_prompt and str(system_prompt).strip():
            out.append({"role": "system", "content": str(system_prompt).strip()})
        for msg in messages:
            role = msg.get("role")
            content = msg.get("content", "")
            if role not in ("user", "assistant", "system"):
                continue
            if role == "system" and out and out[0].get("role") == "system":
                continue
            out.append({"role": role, "content": content})
        return out

    @staticmethod
    def _extract_responses_text(response: Any) -> str:
        """Best-effort assistant text from a Responses API result."""
        out_text = getattr(response, "output_text", None)
        if isinstance(out_text, str) and out_text.strip():
            return out_text.strip()

        output = getattr(response, "output", None) or []
        chunks: List[str] = []

        for item in output:
            item_type = OpenAIProvider._get_item_field(item, "type")
            if item_type == "message":
                for part in OpenAIProvider._get_item_field(item, "content") or []:
                    ptype = OpenAIProvider._get_item_field(part, "type")
                    if ptype == "output_text":
                        t = OpenAIProvider._get_item_field(part, "text")
                        if t:
                            chunks.append(str(t))
            elif isinstance(item, dict) and item.get("type") == "message":
                for part in item.get("content") or []:
                    if isinstance(part, dict) and part.get("type") == "output_text":
                        t = part.get("text")
                        if t:
                            chunks.append(str(t))

        return "".join(chunks).strip()

    @staticmethod
    def _get_item_field(item: Any, name: str) -> Any:
        if item is None:
            return None
        if isinstance(item, dict):
            return item.get(name)
        return getattr(item, name, None)

    @staticmethod
    def _extract_responses_usage(response: Any) -> Tuple[Optional[int], Optional[int], Optional[int]]:
        """Return (input_tokens, output_tokens, total_tokens) from Responses usage."""
        usage = getattr(response, "usage", None)
        if usage is None:
            return None, None, None

        def pick(*names: str) -> Optional[int]:
            for n in names:
                v = getattr(usage, n, None)
                if v is not None:
                    return int(v)
                if isinstance(usage, dict) and n in usage:
                    return int(usage[n])
            return None

        input_tokens = pick("input_tokens", "prompt_tokens")
        output_tokens = pick("output_tokens", "completion_tokens")
        total_tokens = pick("total_tokens")
        if total_tokens is None and input_tokens is not None and output_tokens is not None:
            total_tokens = input_tokens + output_tokens
        return input_tokens, output_tokens, total_tokens

    def _inject_system_prompt(
        self,
        messages: List[Dict[str, str]],
        system_prompt: str,
    ) -> List[Dict[str, str]]:
        """
        Inject system prompt in first user message (for O1 on Chat Completions).
        """
        modified = messages.copy()

        for message in modified:
            if message["role"] == "user":
                message["content"] = (
                    f"<SYSTEM>{system_prompt}</SYSTEM>\n\n"
                    f"{message['content']}"
                )
                break
        else:
            modified.insert(
                0,
                {"role": "user", "content": f"<SYSTEM>{system_prompt}</SYSTEM>"},
            )

        return modified

    def is_available(self) -> bool:
        return self.client is not None

    @property
    def provider_name(self) -> str:
        return "openai"
