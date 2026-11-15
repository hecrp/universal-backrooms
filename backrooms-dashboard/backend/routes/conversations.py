"""
REST API routes for conversation management.

Provides endpoints for:
- Listing available models and templates
- Creating and managing conversations
- Getting conversation status and history
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
from pathlib import Path
import uuid

from services.runner_service import ConversationManager, ConversationConfig

router = APIRouter()

# Global conversation manager instance
conversation_manager = ConversationManager()


class ModelInfo(BaseModel):
    """Model information response."""
    key: str
    display_name: str
    company: str
    api_name: str
    max_tokens: int
    temperature: float


class TemplateInfo(BaseModel):
    """Template information response."""
    name: str
    category: str
    path: str
    languages: List[str]


class CreateConversationRequest(BaseModel):
    """Request body for creating a new conversation."""
    model1: str = Field(..., description="Model key for LM1")
    model2: str = Field(..., description="Model key for LM2")
    template: str = Field(..., description="Template path (category/name)")
    language: str = Field(default="en", description="Template language")
    max_turns: int = Field(default=50, ge=1, le=500, description="Maximum turns")
    mode: str = Field(default="standard", description="Conversation mode")


class ConversationResponse(BaseModel):
    """Response for conversation creation."""
    id: str
    status: str
    models: List[str]
    template: str
    max_turns: int


class ConversationStatus(BaseModel):
    """Detailed conversation status."""
    id: str
    status: str
    models: List[str]
    template: str
    current_turn: int
    max_turns: int
    total_tokens: int
    total_cost: float
    messages_count: int


@router.get("/models", response_model=List[ModelInfo])
async def get_models():
    """
    Get list of available models from config.json.
    """
    try:
        models = conversation_manager.get_available_models()
        return models
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/templates", response_model=Dict[str, List[TemplateInfo]])
async def get_templates():
    """
    Get list of available templates organized by category.
    """
    try:
        templates = conversation_manager.get_available_templates()
        return templates
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/conversations", response_model=ConversationResponse, status_code=201)
async def create_conversation(
    request: CreateConversationRequest,
    background_tasks: BackgroundTasks
):
    """
    Create and start a new conversation.
    
    The conversation runs in the background and can be monitored
    via WebSocket connection.
    """
    try:
        config = ConversationConfig(
            models=[request.model1, request.model2],
            template=request.template,
            language=request.language,
            max_turns=request.max_turns,
            mode=request.mode
        )
        
        conversation_id = conversation_manager.create_conversation(config)
        
        # Start the conversation in background
        background_tasks.add_task(
            conversation_manager.run_conversation,
            conversation_id
        )
        
        return ConversationResponse(
            id=conversation_id,
            status="starting",
            models=config.models,
            template=config.template,
            max_turns=config.max_turns
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conversations", response_model=List[ConversationStatus])
async def list_conversations():
    """
    List all conversations (active and recent).
    """
    try:
        conversations = conversation_manager.list_conversations()
        return conversations
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conversations/{conversation_id}", response_model=ConversationStatus)
async def get_conversation(conversation_id: str):
    """
    Get detailed status of a specific conversation.
    """
    try:
        status = conversation_manager.get_conversation_status(conversation_id)
        if not status:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return status
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/conversations/{conversation_id}")
async def stop_conversation(conversation_id: str):
    """
    Stop a running conversation.
    """
    try:
        success = conversation_manager.stop_conversation(conversation_id)
        if not success:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return {"status": "stopped", "id": conversation_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/conversations/{conversation_id}/pause")
async def pause_conversation(conversation_id: str):
    """
    Pause a running conversation.
    """
    try:
        success = conversation_manager.pause_conversation(conversation_id)
        if not success:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return {"status": "paused", "id": conversation_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/conversations/{conversation_id}/resume")
async def resume_conversation(conversation_id: str):
    """
    Resume a paused conversation.
    """
    try:
        success = conversation_manager.resume_conversation(conversation_id)
        if not success:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return {"status": "running", "id": conversation_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(conversation_id: str):
    """
    Get all messages from a conversation.
    """
    try:
        messages = conversation_manager.get_messages(conversation_id)
        if messages is None:
            raise HTTPException(status_code=404, detail="Conversation not found")
        return {"messages": messages}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/conversations/{conversation_id}/export")
async def export_conversation(conversation_id: str):
    """
    Export a conversation from memory to BackroomsLogs.
    
    This saves the conversation in JSON format compatible with the log-viewer.
    """
    try:
        path = conversation_manager.export_conversation_to_log(conversation_id)
        if not path:
            raise HTTPException(status_code=404, detail="Conversation not found or has no messages")
        return {"status": "exported", "id": conversation_id, "path": path}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/conversations/export-all")
async def export_all_conversations():
    """
    Export all conversations in memory to BackroomsLogs.
    
    Useful for saving conversations before restarting the server.
    """
    try:
        results = conversation_manager.export_all_conversations()
        exported_count = sum(1 for r in results if r["exported"])
        return {
            "status": "completed",
            "total": len(results),
            "exported": exported_count,
            "results": results
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
