"""
Ollama provider implementation for local models.

Supports open-source models running locally without API costs.
Includes robust error handling with exponential backoff retries.
"""

import time
import requests
from typing import List, Dict, Optional

from backrooms.core.models import ModelResponse, ModelConfig
from backrooms.providers.base import AbstractModelProvider
from backrooms.providers.retry_strategy import exponential_backoff


class OllamaProvider(AbstractModelProvider):
    """
    Provider for local models via Ollama.
    Supports Llama, Mistral, Phi, Gemma, Qwen, and other open-source models.
    """
    
    def __init__(
        self,
        config: ModelConfig,
        endpoint: str = "http://localhost:11434/api/chat",
        timeout: int = 60,
        **kwargs
    ):
        """
        Initialize the Ollama provider.
        
        Args:
            config: Model configuration
            endpoint: Ollama endpoint URL
            timeout: Timeout in seconds
            **kwargs: Additional arguments (max_retries, retry_base_delay)
        """
        super().__init__(config, **kwargs)
        self.endpoint = endpoint
        self.timeout = timeout
        
        # Retry configuration
        self.max_retries = kwargs.get('max_retries', 3)
        self.retry_base_delay = kwargs.get('retry_base_delay', 1.0)
        
        self._validate_connection()
    
    def _validate_connection(self):
        """Validate Ollama service availability."""
        try:
            base_url = self.endpoint.replace("/api/chat", "")
            response = requests.get(base_url, timeout=2)
            response.raise_for_status()
        except requests.exceptions.RequestException as e:
            raise ValueError(
                f"Ollama service not available at {self.endpoint}. "
                f"Please start Ollama: ollama serve\n"
                f"Error: {e}"
            )
    
    def generate_response(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None
    ) -> ModelResponse:
        """
        Generate a response using Ollama.
        
        Args:
            messages: Message history
            system_prompt: System prompt
        
        Returns:
            ModelResponse with local model response
        """
        start_time = time.time()
        
        # Prepare messages
        prepared_messages = []
        
        # Add system prompt if present
        if system_prompt:
            prepared_messages.append({
                "role": "system",
                "content": system_prompt
            })
        
        # Add conversation messages
        prepared_messages.extend(messages)
        
        # Prepare payload
        payload = {
            "model": self.config.api_name,
            "messages": prepared_messages,
            "stream": False,
            "options": {
                "temperature": self.config.temperature,
                "num_predict": self.config.max_tokens,
            }
        }
        
        # Implement retries with exponential backoff
        last_exception = None
        
        for attempt in range(self.max_retries):
            try:
                # Call API
                response = requests.post(
                    self.endpoint,
                    json=payload,
                    timeout=self.timeout
                )
                response.raise_for_status()
                data = response.json()
                break  # Success, exit loop
            
            except requests.exceptions.Timeout as e:
                last_exception = e
                wait_time = exponential_backoff(attempt, self.retry_base_delay)
                print(f"[WARN] Ollama timeout (attempt {attempt + 1}/{self.max_retries}). Waiting {wait_time:.1f}s...")
                
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                continue
            
            except requests.exceptions.ConnectionError as e:
                last_exception = e
                wait_time = exponential_backoff(attempt, self.retry_base_delay)
                print(f"[WARN] Connection error with Ollama (attempt {attempt + 1}/{self.max_retries}). Waiting {wait_time:.1f}s...")
                
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                continue
            
            except requests.exceptions.HTTPError as e:
                # HTTP errors - only retry for 5xx
                if e.response and e.response.status_code >= 500:
                    last_exception = e
                    wait_time = exponential_backoff(attempt, self.retry_base_delay)
                    print(f"[WARN] Ollama server error (attempt {attempt + 1}/{self.max_retries}). Waiting {wait_time:.1f}s...")
                    
                    if attempt < self.max_retries - 1:
                        time.sleep(wait_time)
                    continue
                else:
                    # 4xx errors - don't retry
                    raise
            
            except requests.exceptions.RequestException as e:
                last_exception = e
                wait_time = exponential_backoff(attempt, self.retry_base_delay)
                print(f"[WARN] Ollama request error (attempt {attempt + 1}/{self.max_retries}). Waiting {wait_time:.1f}s...")
                
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                continue
        else:
            # All retries failed
            raise RuntimeError(
                f"Ollama API request failed after {self.max_retries} attempts"
            ) from last_exception
        
        # Calculate latency
        latency_ms = (time.time() - start_time) * 1000
        
        # Validate response
        if "message" not in data:
            raise ValueError("Invalid response from Ollama API")
        
        text = data["message"]["content"]
        
        # Ollama doesn't always return precise token counts
        # Use estimate: ~4 characters per token
        estimated_output_tokens = len(text) // 4
        estimated_input_tokens = sum(len(m.get("content", "")) for m in prepared_messages) // 4
        estimated_total = estimated_input_tokens + estimated_output_tokens
        
        return ModelResponse(
            text=text,
            tokens_used=estimated_total,
            input_tokens=estimated_input_tokens,
            output_tokens=estimated_output_tokens,
            latency_ms=latency_ms
        )
    
    def is_available(self) -> bool:
        """Check if Ollama is available."""
        try:
            base_url = self.endpoint.replace("/api/chat", "")
            response = requests.get(base_url, timeout=2)
            return response.status_code == 200
        except:
            return False
    
    @property
    def provider_name(self) -> str:
        return "ollama"
