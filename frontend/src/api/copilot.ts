/* Copilot API client (Phase 22). */

const BASE = "/api/v1/copilot";

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) throw new Error(`API ${res.status}: ${await res.text()}`);
  return res.json();
}

export interface CopilotMessage {
  role: "user" | "assistant";
  content: string;
  sources?: string[];
  suggestions?: string[];
  tool?: string | null;
}

export interface ChatResponse {
  message: string;
  conversation_id: string;
  tool_used: string | null;
  sources: { type: string; query: string }[];
  suggestions: string[];
}

export async function chat(message: string, conversationId?: string): Promise<ChatResponse> {
  return fetchJson<ChatResponse>(`${BASE}/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message, conversation_id: conversationId }),
  });
}

export async function getHistory(conversationId: string): Promise<CopilotMessage[]> {
  return fetchJson<CopilotMessage[]>(`${BASE}/history?conversation_id=${conversationId}`);
}

export async function getTools(): Promise<{ name: string; description: string }[]> {
  return fetchJson(`${BASE}/tools`);
}
