"""
Cache utilities for providers.

Centralizes cache control logic to avoid duplication across providers.
"""

from typing import List, Dict, Any, Optional, Union

# Cache configuration constants
CACHE_THRESHOLD_MESSAGES = 3  # Minimum messages to activate cache
CACHE_THRESHOLD_LONG_CONVERSATION = 10  # Threshold for long conversations
CACHE_MESSAGE_POSITION = 1  # Position of second message to cache
CACHE_RECENT_POSITION_OFFSET = 3  # Offset from end for recent message caching


def should_cache_message(message_index: int, total_messages: int) -> bool:
    """
    Determine if a message should be cached based on strategy.
    
    Strategy:
    - If 3+ messages: cache second message (index 1, template initial context)
    - If 10+ messages: also cache message at position -3 (mid-history)
    
    Args:
        message_index: Message index in list (0-indexed)
        total_messages: Total number of messages
    
    Returns:
        True if message should be cached
    """
    if total_messages < CACHE_THRESHOLD_MESSAGES:
        return False
    
    # Cache second message (after initial context)
    if message_index == CACHE_MESSAGE_POSITION:
        return True
    
    # Cache recent message in long conversations
    if total_messages >= CACHE_THRESHOLD_LONG_CONVERSATION:
        cache_position = total_messages - CACHE_RECENT_POSITION_OFFSET
        if message_index == cache_position:
            return True
    
    return False


def format_content_block(content: Union[str, Dict[str, Any], List[Any]]) -> Dict[str, Any]:
    """
    Format message content into a standard content block.
    
    Args:
        content: Message content (string or dict)
    
    Returns:
        Dictionary with formatted content block
    """
    if isinstance(content, str):
        return {
            "type": "text",
            "text": content
        }
    elif isinstance(content, dict):
        return content
    else:
        # If list, take first element
        if isinstance(content, list) and content:
            return format_content_block(content[0])
        return {"type": "text", "text": str(content)}


def apply_cache_control(messages: List[Dict[str, str]]) -> List[Dict[str, Any]]:
    """
    Apply cache_control to appropriate messages for caching optimization.
    
    This function centralizes the cache logic that was duplicated between
    AnthropicProvider and AnthropicBatchProvider.
    
    Args:
        messages: Original message list
    
    Returns:
        Message list with cache_control applied where appropriate
    """
    if len(messages) < CACHE_THRESHOLD_MESSAGES:
        return messages
    
    cached_messages = []
    
    for i, msg in enumerate(messages):
        # Create message copy
        new_msg = {
            "role": msg["role"],
            "content": []
        }
        
        # Format content
        content_block = format_content_block(msg["content"])
        
        # Decide whether to cache this message
        if should_cache_message(i, len(messages)):
            content_block["cache_control"] = {"type": "ephemeral"}
        
        # Ensure content is a list
        new_msg["content"] = [content_block]
        
        cached_messages.append(new_msg)
    
    return cached_messages


def prepare_system_prompt_with_cache(
    system_prompt: str,
    enable_caching: bool = True
) -> Any:
    """
    Prepare system prompt with cache control if enabled.
    
    Args:
        system_prompt: System prompt as string
        enable_caching: Whether to enable caching
    
    Returns:
        Formatted system prompt (string if no caching, list with cache control if yes)
    """
    if not enable_caching:
        return system_prompt
    
    return [
        {
            "type": "text",
            "text": system_prompt,
            "cache_control": {"type": "ephemeral"}
        }
    ]
