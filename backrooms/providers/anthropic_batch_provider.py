"""
Anthropic Batch API provider implementation.

Processes batches of requests with 50% discount and async processing.
Documentation: https://docs.anthropic.com/en/api/creating-message-batches
"""

import time
import json
from typing import List, Dict, Optional, Any
from enum import Enum

import anthropic

from backrooms.core.models import ModelResponse, ModelConfig
from backrooms.providers.base import AbstractModelProvider
from backrooms.providers.anthropic_params import build_create_params, extract_assistant_text


class BatchStatus(Enum):
    """Possible batch states."""
    IN_PROGRESS = "in_progress"
    ENDED = "ended"
    CANCELING = "canceling"
    CANCELED = "canceled"


class RequestStatus(Enum):
    """Possible individual request states."""
    SUCCEEDED = "succeeded"
    ERRORED = "errored"
    EXPIRED = "expired"
    CANCELED = "canceled"


class AnthropicBatchProvider(AbstractModelProvider):
    """
    Provider for batch processing with Anthropic Claude.
    
    Features:
    - Process up to 10,000 requests per batch
    - 50% cost discount
    - Async processing (up to 24 hours)
    - Automatic result polling
    - Prompt Caching support in batches
    
    Ideal for:
    - Bulk conversation analysis
    - Parallel evaluations
    - Tasks not requiring real-time responses
    """
    
    def __init__(self, config: ModelConfig, api_key: str, **kwargs):
        """
        Initialize the Anthropic batch provider.
        
        Args:
            config: Model configuration
            api_key: Anthropic API key
            **kwargs: Additional arguments (poll_interval, max_wait_time)
        """
        super().__init__(config, **kwargs)
        self.client = anthropic.Client(api_key=api_key)
        
        # Polling configuration
        self.poll_interval = kwargs.get('poll_interval', 10)  # seconds
        self.max_wait_time = kwargs.get('max_wait_time', 86400)  # 24 hours default
        
        # Prompt caching enabled by default
        self.enable_caching = kwargs.get('enable_caching', True)
        
        # Current batch
        self.current_batch_id = None
        self.requests = []
    
    def create_batch_request(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: Optional[str] = None,
        custom_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Create an individual request to include in a batch.
        
        Args:
            messages: Message history
            system_prompt: System prompt
            custom_id: Unique ID for this request (for result correlation)
        
        Returns:
            Dictionary with formatted request
        """
        # Generate custom_id if not provided
        if not custom_id:
            custom_id = f"req_{len(self.requests)}_{int(time.time())}"
        
        params = build_create_params(
            self.config,
            messages,
            system_prompt=system_prompt,
            enable_caching=self.enable_caching,
        )

        return {
            "custom_id": custom_id,
            "params": params
        }
    
    def add_request(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: Optional[str] = None,
        custom_id: Optional[str] = None
    ) -> str:
        """
        Add a request to the current batch.
        
        Args:
            messages: Message history
            system_prompt: System prompt
            custom_id: Unique ID for this request
        
        Returns:
            The custom_id of the added request
        """
        request = self.create_batch_request(messages, system_prompt, custom_id)
        self.requests.append(request)
        return request["custom_id"]
    
    def submit_batch(self) -> str:
        """
        Submit the current batch to Anthropic API.
        
        Returns:
            Created batch ID
        
        Raises:
            ValueError: If batch is empty
        """
        if not self.requests:
            raise ValueError("Cannot submit empty batch")
        
        # Create batch
        batch = self.client.messages.batches.create(
            requests=self.requests
        )
        
        self.current_batch_id = batch.id
        
        # Clear requests for next batch
        self.requests = []
        
        return batch.id
    
    def get_batch_status(self, batch_id: Optional[str] = None) -> Dict[str, Any]:
        """
        Get current batch status.
        
        Args:
            batch_id: Batch ID (uses current if not specified)
        
        Returns:
            Dictionary with batch information
        """
        if batch_id is None:
            batch_id = self.current_batch_id
        
        if not batch_id:
            raise ValueError("No batch ID provided or current batch")
        
        batch = self.client.messages.batches.retrieve(batch_id)
        
        return {
            "id": batch.id,
            "status": batch.processing_status,
            "created_at": batch.created_at,
            "expires_at": batch.expires_at,
            "ended_at": batch.ended_at,
            "request_counts": {
                "processing": batch.request_counts.processing,
                "succeeded": batch.request_counts.succeeded,
                "errored": batch.request_counts.errored,
                "canceled": batch.request_counts.canceled,
                "expired": batch.request_counts.expired,
            }
        }
    
    def wait_for_batch(self, batch_id: Optional[str] = None, callback=None) -> Dict[str, Any]:
        """
        Wait for batch completion with automatic polling.
        
        Args:
            batch_id: Batch ID (uses current if not specified)
            callback: Optional function to call on each status update
        
        Returns:
            Final batch status
        
        Raises:
            TimeoutError: If max wait time exceeded
        """
        if batch_id is None:
            batch_id = self.current_batch_id
        
        start_time = time.time()
        
        while True:
            # Check timeout
            elapsed = time.time() - start_time
            if elapsed > self.max_wait_time:
                raise TimeoutError(
                    f"Batch {batch_id} did not complete within {self.max_wait_time}s"
                )
            
            # Get status
            status = self.get_batch_status(batch_id)
            
            # Status update callback
            if callback:
                callback(status)
            
            # Check if completed
            if status["status"] == BatchStatus.ENDED.value:
                return status
            
            # Check if canceled
            if status["status"] in [BatchStatus.CANCELED.value, BatchStatus.CANCELING.value]:
                raise RuntimeError(f"Batch {batch_id} was canceled")
            
            # Wait before next poll
            time.sleep(self.poll_interval)
    
    def get_batch_results(self, batch_id: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get results from a completed batch.
        
        Args:
            batch_id: Batch ID (uses current if not specified)
        
        Returns:
            List of results with format {custom_id, result_type, result}
        """
        if batch_id is None:
            batch_id = self.current_batch_id
        
        if not batch_id:
            raise ValueError("No batch ID provided or current batch")
        
        results = []
        
        # Iterate over all results
        try:
            for result in self.client.messages.batches.results(batch_id):
                results.append({
                    "custom_id": result.custom_id,
                    "result_type": result.result.type,
                    "result": result.result
                })
        except Exception as e:
            raise RuntimeError(f"Error retrieving batch results: {str(e)}")
        
        return results
    
    def cancel_batch(self, batch_id: Optional[str] = None):
        """
        Cancel an in-progress batch.
        
        Args:
            batch_id: Batch ID (uses current if not specified)
        """
        if batch_id is None:
            batch_id = self.current_batch_id
        
        if not batch_id:
            raise ValueError("No batch ID provided or current batch")
        
        self.client.messages.batches.cancel(batch_id)
    
    def generate_response(
        self,
        messages: List[Dict[str, Any]],
        system_prompt: Optional[str] = None
    ) -> ModelResponse:
        """
        Generate a synchronous response (doesn't use batching).
        For batch mode, use add_request() + submit_batch() + wait_for_batch().
        
        This method maintains compatibility with AbstractModelProvider,
        but to leverage batching use the specific methods.
        
        Args:
            messages: Message history
            system_prompt: System prompt
        
        Returns:
            ModelResponse with Claude's response
        """
        start_time = time.time()
        
        # Create single-request batch
        custom_id = f"sync_req_{int(time.time())}"
        self.add_request(messages, system_prompt, custom_id)
        
        # Submit and wait
        batch_id = self.submit_batch()
        self.wait_for_batch(batch_id)
        
        # Get result
        results = self.get_batch_results(batch_id)
        
        if not results:
            raise ValueError("No results returned from batch")
        
        result = results[0]["result"]
        
        # Check errors
        result_type = results[0]["result_type"]
        if result_type == "errored":
            error = result.error
            error_type = getattr(error, 'type', 'Unknown')
            error_message = getattr(error, 'message', 'No error message')
            raise RuntimeError(f"Batch request failed: {error_type} - {error_message}")
        elif result_type != "succeeded":
            raise RuntimeError(f"Batch request ended with status: {result_type}")
        
        # Extract successful response
        message = result.message
        latency_ms = (time.time() - start_time) * 1000
        
        # Validate response
        if not message.content:
            raise ValueError("Empty response from Anthropic Batch API")
        
        # Extract tokens
        input_tokens = message.usage.input_tokens
        output_tokens = message.usage.output_tokens
        
        return ModelResponse(
            text=extract_assistant_text(message.content),
            tokens_used=input_tokens + output_tokens,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            latency_ms=latency_ms
        )
    
    
    def is_available(self) -> bool:
        """Check if client is initialized."""
        return self.client is not None
    
    @property
    def provider_name(self) -> str:
        return "anthropic_batch"
