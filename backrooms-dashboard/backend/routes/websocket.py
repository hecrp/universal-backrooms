"""
WebSocket routes for real-time conversation streaming.

Provides WebSocket endpoints for:
- Subscribing to conversation message streams
- Receiving real-time updates on conversation status
"""

import asyncio
from typing import Dict, Set
from fastapi import APIRouter, WebSocket, WebSocketDisconnect

router = APIRouter()


class ConnectionManager:
    """Manages WebSocket connections for conversation streams."""
    
    def __init__(self):
        self.connections: Dict[str, Set[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, conversation_id: str):
        """Accept and register a new WebSocket connection."""
        await websocket.accept()
        
        if conversation_id not in self.connections:
            self.connections[conversation_id] = set()
        self.connections[conversation_id].add(websocket)
        print(f"[WS] Client connected to {conversation_id}")
    
    def disconnect(self, websocket: WebSocket, conversation_id: str):
        """Remove a WebSocket connection."""
        if conversation_id in self.connections:
            self.connections[conversation_id].discard(websocket)
            if not self.connections[conversation_id]:
                del self.connections[conversation_id]
        print(f"[WS] Client disconnected from {conversation_id}")


# Global connection manager
manager = ConnectionManager()


@router.websocket("/ws/conversations/{conversation_id}")
async def websocket_conversation(websocket: WebSocket, conversation_id: str):
    """
    WebSocket endpoint for streaming conversation messages.
    """
    print(f"[WS] New connection request for {conversation_id}")
    
    # Import here to get the same singleton instance used by routes
    from routes.conversations import conversation_manager
    
    # Accept the WebSocket connection FIRST
    try:
        await manager.connect(websocket, conversation_id)
    except Exception as e:
        print(f"[WS] Failed to accept connection: {e}")
        return
    
    message_queue: asyncio.Queue = asyncio.Queue()
    
    def message_callback(message: dict):
        """Callback to receive messages from the runner."""
        try:
            asyncio.get_event_loop().call_soon_threadsafe(
                message_queue.put_nowait, message
            )
        except Exception as e:
            print(f"[WS] Callback error: {e}")
    
    try:
        # Check if conversation exists
        status = conversation_manager.get_conversation_status(conversation_id)
        
        if not status:
            print(f"[WS] Conversation {conversation_id} not found")
            await websocket.send_json({
                "type": "error",
                "error": "Conversation not found",
                "conversation_id": conversation_id
            })
            return
        
        print(f"[WS] Conversation found: {status}")
        
        # Register callback with conversation manager
        conversation_manager.register_callback(conversation_id, message_callback)
        
        # Send current conversation state
        await websocket.send_json({
            "type": "state",
            "conversation_id": conversation_id,
            "status": status["status"],
            "current_turn": status["current_turn"],
            "messages_count": status["messages_count"]
        })
        
        # Send existing messages if any
        messages = conversation_manager.get_messages(conversation_id)
        if messages:
            print(f"[WS] Sending {len(messages)} existing messages")
            await websocket.send_json({
                "type": "history",
                "messages": messages
            })
        
        # Main loop - handle both receiving and sending
        while True:
            # Check for incoming messages (with timeout)
            try:
                # Non-blocking check for queue messages
                while not message_queue.empty():
                    msg = message_queue.get_nowait()
                    print(f"[WS] Sending message: {msg.get('type')}")
                    await websocket.send_json(msg)
                
                # Try to receive with short timeout
                try:
                    data = await asyncio.wait_for(
                        websocket.receive_json(),
                        timeout=0.1
                    )
                    action = data.get("action")
                    print(f"[WS] Received action: {action}")
                    
                    if action == "pause":
                        conversation_manager.pause_conversation(conversation_id)
                    elif action == "resume":
                        conversation_manager.resume_conversation(conversation_id)
                    elif action == "stop":
                        conversation_manager.stop_conversation(conversation_id)
                    elif action == "ping":
                        await websocket.send_json({"type": "pong"})
                        
                except asyncio.TimeoutError:
                    pass  # No message received, continue loop
                    
            except WebSocketDisconnect:
                print(f"[WS] Client disconnected")
                break
            except Exception as e:
                print(f"[WS] Loop error: {e}")
                break
            
            await asyncio.sleep(0.05)  # Small delay to prevent tight loop
        
    except WebSocketDisconnect:
        print(f"[WS] WebSocket disconnected for {conversation_id}")
    except Exception as e:
        print(f"[WS] Error: {e}")
        import traceback
        traceback.print_exc()
        try:
            await websocket.send_json({"type": "error", "error": str(e)})
        except:
            pass
    finally:
        conversation_manager.unregister_callback(conversation_id, message_callback)
        manager.disconnect(websocket, conversation_id)
