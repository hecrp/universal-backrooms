// API client for the Backrooms Dashboard backend

// Use relative paths in development (Vite proxy) and absolute in production
const API_BASE = import.meta.env.DEV ? '/api' : 'http://localhost:8000/api';

export interface ApiError {
  detail: string;
}

async function handleResponse<T>(response: Response): Promise<T> {
  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: 'Unknown error' }));
    throw new Error(error.detail || `HTTP ${response.status}`);
  }
  return response.json();
}

export async function getModels() {
  const response = await fetch(`${API_BASE}/models`);
  return handleResponse(response);
}

export async function getTemplates() {
  const response = await fetch(`${API_BASE}/templates`);
  return handleResponse(response);
}

export async function createConversation(config: {
  model1: string;
  model2: string;
  template: string;
  language: string;
  max_turns: number;
  mode: string;
}) {
  const response = await fetch(`${API_BASE}/conversations`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(config),
  });
  return handleResponse(response);
}

export async function getConversations() {
  const response = await fetch(`${API_BASE}/conversations`);
  return handleResponse(response);
}

export async function getConversation(id: string) {
  const response = await fetch(`${API_BASE}/conversations/${id}`);
  return handleResponse(response);
}

export async function stopConversation(id: string) {
  const response = await fetch(`${API_BASE}/conversations/${id}`, {
    method: 'DELETE',
  });
  return handleResponse(response);
}

export async function pauseConversation(id: string) {
  const response = await fetch(`${API_BASE}/conversations/${id}/pause`, {
    method: 'POST',
  });
  return handleResponse(response);
}

export async function resumeConversation(id: string) {
  const response = await fetch(`${API_BASE}/conversations/${id}/resume`, {
    method: 'POST',
  });
  return handleResponse(response);
}

export async function getConversationMessages(id: string) {
  const response = await fetch(`${API_BASE}/conversations/${id}/messages`);
  return handleResponse(response);
}
