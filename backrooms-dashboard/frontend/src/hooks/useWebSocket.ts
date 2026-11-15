import { useEffect, useRef, useCallback } from 'react';
import { useConversationStore } from '../stores/conversationStore';
import type { WebSocketMessage, Message } from '../types';

// Connect directly to backend for WebSocket (bypass Vite proxy for better reliability)
const WS_BASE = 'ws://localhost:8000';

export function useWebSocket(conversationId: string | null) {
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<number | null>(null);
  
  const { 
    addMessage, 
    updateConversation, 
    setTyping, 
    clearTyping,
    setMessages 
  } = useConversationStore();
  
  const connect = useCallback(() => {
    if (!conversationId) return;
    
    // Close existing connection
    if (wsRef.current) {
      wsRef.current.close();
    }
    
    const ws = new WebSocket(`${WS_BASE}/ws/conversations/${conversationId}`);
    wsRef.current = ws;
    
    ws.onopen = () => {
      console.log(`WebSocket connected for conversation ${conversationId}`);
    };
    
    ws.onmessage = (event) => {
      try {
        const data: WebSocketMessage = JSON.parse(event.data);
        handleMessage(conversationId, data);
      } catch (error) {
        console.error('Failed to parse WebSocket message:', error);
      }
    };
    
    ws.onclose = (event) => {
      console.log(`WebSocket closed for conversation ${conversationId}`, event.code, event.reason);
      
      // Only reconnect if not intentionally closed and not an error state
      // Code 1000 = normal close, 4004 = conversation not found
      if (event.code !== 1000 && event.code !== 4004 && event.code !== 4000) {
        // Don't reconnect if already reconnecting
        if (reconnectTimeoutRef.current) return;
        
        reconnectTimeoutRef.current = window.setTimeout(() => {
          console.log('Attempting WebSocket reconnect...');
          reconnectTimeoutRef.current = null;
          connect();
        }, 5000); // Wait longer before reconnecting
      }
    };
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
  }, [conversationId]);
  
  const handleMessage = useCallback((convId: string, data: WebSocketMessage) => {
    switch (data.type) {
      case 'state':
        updateConversation(convId, {
          status: data.status as 'created' | 'running' | 'paused' | 'completed' | 'stopped' | 'error',
          current_turn: data.current_turn as number,
          messages_count: data.messages_count as number,
        });
        break;
        
      case 'history':
        if (Array.isArray(data.messages)) {
          setMessages(convId, data.messages as Message[]);
        }
        break;
        
      case 'message':
        clearTyping(convId);
        addMessage(convId, {
          type: 'message',
          actor: data.actor as string,
          model: data.model as string,
          content: data.content as string,
          turn: data.turn as number,
          tokens: data.tokens as number | undefined,
          input_tokens: data.input_tokens as number | undefined,
          output_tokens: data.output_tokens as number | undefined,
          latency_ms: data.latency_ms as number | undefined,
          cost: data.cost as number | undefined,
          timestamp: data.timestamp as string,
        });
        updateConversation(convId, {
          current_turn: data.turn as number,
          total_tokens: (data.tokens as number) || 0,
        });
        break;
        
      case 'typing':
        setTyping(convId, data.actor as string, data.model as string);
        break;
        
      case 'retrying':
        // Mark conversation as retrying and store retry info
        updateConversation(convId, {
          is_retrying: true,
          retry_info: {
            actor: data.actor as string,
            model: data.model as string,
            attempt: data.attempt as number,
            wait_seconds: data.wait_seconds as number,
            error: (data.error as string) || 'Unknown error',
          },
        });
        clearTyping(convId); // Clear typing indicator during retry
        break;
        
      case 'retry_success':
        // Clear retrying state on success
        updateConversation(convId, {
          is_retrying: false,
          retry_info: undefined,
        });
        break;
        
      case 'status':
        updateConversation(convId, {
          status: data.status as 'created' | 'running' | 'paused' | 'completed' | 'stopped' | 'error',
        });
        if (data.stats) {
          const stats = data.stats as Record<string, number>;
          updateConversation(convId, {
            total_tokens: stats.total_tokens,
            total_cost: stats.total_cost,
          });
        }
        break;
        
      case 'session_end':
        clearTyping(convId);
        updateConversation(convId, {
          status: 'completed',
        });
        break;
        
      case 'error':
        clearTyping(convId);
        updateConversation(convId, {
          status: 'error',
          error: data.error as string,
        });
        // Close WebSocket on conversation error - don't reconnect
        if (wsRef.current) {
          wsRef.current.close(4000, 'Conversation error');
        }
        break;
    }
  }, [addMessage, updateConversation, setTyping, clearTyping, setMessages]);
  
  const sendAction = useCallback((action: string) => {
    if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({ action }));
    }
  }, []);
  
  const pause = useCallback(() => sendAction('pause'), [sendAction]);
  const resume = useCallback(() => sendAction('resume'), [sendAction]);
  const stop = useCallback(() => sendAction('stop'), [sendAction]);
  
  useEffect(() => {
    connect();
    
    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close(1000);
      }
    };
  }, [connect]);
  
  return { pause, resume, stop };
}
