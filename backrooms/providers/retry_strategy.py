"""
Retry strategy utilities for error handling.

Provides reusable utilities for exponential backoff and retries
across all providers.
"""

import time
import random
from typing import Callable, Optional, Type, Tuple, Any
from functools import wraps


def exponential_backoff(
    attempt: int,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    jitter: bool = True
) -> float:
    """
    Calculate wait time using exponential backoff with optional jitter.
    
    Args:
        attempt: Attempt number (0-indexed)
        base_delay: Base delay in seconds
        max_delay: Maximum delay in seconds
        jitter: Whether to add random jitter (+/-20%)
    
    Returns:
        Wait time in seconds
    """
    # Exponential backoff: base_delay * (2 ^ attempt)
    wait_time = min(base_delay * (2 ** attempt), max_delay)
    
    if jitter:
        # Add random jitter (+/-20%) to avoid thundering herd
        jitter_value = wait_time * 0.2 * (random.random() * 2 - 1)
        wait_time += jitter_value
    
    return wait_time


class RetryConfig:
    """Configuration for retry strategies."""
    
    def __init__(
        self,
        max_retries: int = 5,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        jitter: bool = True,
        retryable_exceptions: Optional[Tuple[Type[Exception], ...]] = None
    ):
        """
        Args:
            max_retries: Maximum number of retries
            base_delay: Base delay in seconds for exponential backoff
            max_delay: Maximum delay in seconds
            jitter: Whether to use random jitter
            retryable_exceptions: Tuple of exceptions to retry on
        """
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.jitter = jitter
        self.retryable_exceptions = retryable_exceptions or (Exception,)


def retry_with_backoff(
    func: Callable,
    retry_config: RetryConfig,
    error_callback: Optional[Callable[[Exception, int], None]] = None
) -> Any:
    """
    Execute a function with retries and exponential backoff.
    
    Args:
        func: Function to execute
        retry_config: Retry configuration
        error_callback: Optional callback on each error (exception, attempt)
    
    Returns:
        Function result
    
    Raises:
        Exception: If all retries fail
    """
    last_exception = None
    
    for attempt in range(retry_config.max_retries):
        try:
            return func()
        
        except retry_config.retryable_exceptions as e:
            last_exception = e
            
            # Call callback if provided
            if error_callback:
                error_callback(e, attempt + 1)
            
            # If last attempt, propagate error
            if attempt == retry_config.max_retries - 1:
                break
            
            # Calculate wait time
            wait_time = exponential_backoff(
                attempt,
                retry_config.base_delay,
                retry_config.max_delay,
                retry_config.jitter
            )
            
            # Wait before retrying
            time.sleep(wait_time)
    
    # All retries failed
    raise RuntimeError(
        f"Operation failed after {retry_config.max_retries} attempts"
    ) from last_exception


def retry_decorator(retry_config: RetryConfig):
    """
    Decorator to apply retries to functions.
    
    Example:
        @retry_decorator(RetryConfig(max_retries=3))
        def my_function():
            # code that may fail
            pass
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            return retry_with_backoff(
                lambda: func(*args, **kwargs),
                retry_config
            )
        return wrapper
    return decorator
