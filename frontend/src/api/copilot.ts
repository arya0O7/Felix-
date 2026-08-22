/* Copilot API client (Phase 22). */

import { fetchJson } from "../lib/http";

const BASE = "/api/v1/copilot";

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
