"""
CLI provider implementation for World Interface.

Enables interaction with system tools and commands.
Includes robust error handling with exponential backoff retries.
"""

import time
import requests
from typing import List, Dict, Optional

from backrooms.core.models import ModelResponse, ModelConfig
from backrooms.providers.base import AbstractModelProvider
from backrooms.providers.retry_strategy import exponential_backoff


class CLIProvider(AbstractModelProvider):
    """
    Provider for World Interface (CLI).
    Enables models to interact with the system via commands.
    """
    
    def __init__(
        self,
        config: ModelConfig,
        api_key: str,
        url: str = "http://localhost:3000/v1/chat/completions",
        timeout: int = 30,
        **kwargs
    ):
        """
        Initialize the CLI provider.
        
        Args:
            config: Model configuration
            api_key: Bearer token for authentication
            url: World Interface URL
            timeout: Timeout in seconds
            **kwargs: Additional arguments (max_retries, retry_base_delay)
        """
        super().__init__(config, **kwargs)
        self.api_key = api_key
        self.url = url
        self.timeout = timeout
        
        # Retry configuration
        self.max_retries = kwargs.get('max_retries', 3)
        self.retry_base_delay = kwargs.get('retry_base_delay', 1.0)
    
    def generate_response(
        self,
        messages: List[Dict[str, str]],
        system_prompt: Optional[str] = None
    ) -> ModelResponse:
        """
        Generate a response by executing commands via World Interface.
        
        Args:
            messages: Message history (only last message used)
            system_prompt: Ignored for CLI
        
        Returns:
            ModelResponse with command output
        """
        start_time = time.time()
        
        # CLI typically only uses last message
        last_message = messages[-1]["content"] if messages else ""
        
        # Prepare request
        payload = {
            "messages": [{"role": "user", "content": last_message}]
        }
        
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        
        # Implement retries with exponential backoff
        last_exception = None
        
        for attempt in range(self.max_retries):
            try:
                # Call API
                response = requests.post(
                    self.url,
                    json=payload,
                    headers=headers,
                    timeout=self.timeout
                )
                response.raise_for_status()
                data = response.json()
                break  # Success, exit loop
            
            except requests.exceptions.Timeout as e:
                last_exception = e
                wait_time = exponential_backoff(attempt, self.retry_base_delay)
                print(f"[WARN] World Interface timeout (attempt {attempt + 1}/{self.max_retries}). Waiting {wait_time:.1f}s...")
                
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                continue
            
            except requests.exceptions.ConnectionError as e:
                last_exception = e
                wait_time = exponential_backoff(attempt, self.retry_base_delay)
                print(f"[WARN] World Interface connection error (attempt {attempt + 1}/{self.max_retries}). Waiting {wait_time:.1f}s...")
                
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                continue
            
            except requests.exceptions.HTTPError as e:
                # HTTP errors - only retry for 5xx
                if e.response and e.response.status_code >= 500:
                    last_exception = e
                    wait_time = exponential_backoff(attempt, self.retry_base_delay)
                    print(f"[WARN] World Interface server error (attempt {attempt + 1}/{self.max_retries}). Waiting {wait_time:.1f}s...")
                    
                    if attempt < self.max_retries - 1:
                        time.sleep(wait_time)
                    continue
                else:
                    # 4xx errors - don't retry
                    raise
            
            except requests.exceptions.RequestException as e:
                last_exception = e
                wait_time = exponential_backoff(attempt, self.retry_base_delay)
                print(f"[WARN] World Interface request error (attempt {attempt + 1}/{self.max_retries}). Waiting {wait_time:.1f}s...")
                
                if attempt < self.max_retries - 1:
                    time.sleep(wait_time)
                continue
        else:
            # All retries failed
            raise RuntimeError(
                f"World Interface request failed after {self.max_retries} attempts"
            ) from last_exception
        
        # Calculate latency
        latency_ms = (time.time() - start_time) * 1000
        
        # Extract response
        cli_response = data["choices"][0]["message"]["content"]
        
        return ModelResponse(
            text=cli_response,
            tokens_used=None,  # CLI doesn't report tokens
            input_tokens=None,
            output_tokens=None,
            latency_ms=latency_ms
        )
    
    def is_available(self) -> bool:
        """Check if World Interface is available."""
        try:
            response = requests.get(self.url.replace("/v1/chat/completions", "/health"), timeout=2)
            return response.status_code == 200
        except:
            return False
    
    @property
    def provider_name(self) -> str:
        return "cli"
