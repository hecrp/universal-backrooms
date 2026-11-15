// Types for the Backrooms Dashboard

export interface ModelInfo {
  key: string;
  display_name: string;
  company: string;
  api_name: string;
  max_tokens: number;
  temperature: number;
}

export interface TemplateInfo {
  name: string;
  category: string;
  path: string;
  languages: string[];
}

export interface ConversationConfig {
  model1: string;
  model2: string;
  template: string;
  language: string;
  max_turns: number;
  mode: string;
}

export interface Message {
  type: string;
  actor: string;
  model?: string;
  content: string;
  turn: number;
  tokens?: number;
  input_tokens?: number;
  output_tokens?: number;
  latency_ms?: number;
  cost?: number;
  timestamp: string;
}

export interface ConversationStatus {
  id: string;
  status: 'created' | 'running' | 'paused' | 'completed' | 'stopped' | 'error';
  models: string[];
  template: string;
  current_turn: number;
  max_turns: number;
  total_tokens: number;
  total_cost: number;
  messages_count: number;
}

export interface ConversationState extends ConversationStatus {
  messages: Message[];
  error?: string;
  is_retrying?: boolean;
  retry_info?: {
    actor: string;
    model: string;
    attempt: number;
    wait_seconds: number;
    error: string;
  };
}

export interface WebSocketMessage {
  type: 'status' | 'message' | 'typing' | 'error' | 'session_start' | 'session_end' | 'state' | 'history' | 'pong' | 'retrying' | 'retry_success';
  [key: string]: unknown;
}

export type ConversationView = 'form' | 'conversation';
