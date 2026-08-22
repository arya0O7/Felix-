/* Hermes AI Copilot Chat UI (Phase 22). */

import { useState, useRef, useEffect } from "react";

import { authFetch } from "../../lib/http";

interface Message {
  role: "user" | "assistant";
  content: string;
  sources?: string[];
  suggestions?: string[];
  tool?: string | null;
  timestamp?: string;
}

const COPILOT_API = "/api/v1/copilot";

const STARTER_SUGGESTIONS = [
  "What is the current market structure?",
  "Why was my last trade rejected?",
  "Show me today's evidence summary",
  "Check system health",
  "What experiments are running?",
  "How is my portfolio exposed?",
  "Explain the decision trace for my last Gold trade",
  "Compare winning vs losing trades",
];

export default function CopilotChat() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [convId, setConvId] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const send = async (text?: string) => {
    const msg = text || input.trim();
    if (!msg || loading) return;

    const userMsg: Message = { role: "user", content: msg, timestamp: new Date().toISOString() };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setLoading(true);

    try {
      const res = await authFetch(`${COPILOT_API}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: msg, conversation_id: convId }),
      });
      const data = await res.json();
      setConvId(data.conversation_id);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: data.message,
          sources: data.sources?.map((s: { type: string }) => s.type) || [],
          suggestions: data.suggestions || [],
          tool: data.tool_used,
          timestamp: new Date().toISOString(),
        },
      ]);
    } catch {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "Error connecting to Hermes. Please try again." },
      ]);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100vh", background: "#0d1117" }}>
      {/* Header */}
      <div style={{ padding: "12px 20px", borderBottom: "1px solid #21262d", display: "flex", alignItems: "center", gap: 10 }}>
        <span style={{ fontSize: 20 }}>🤖</span>
        <div>
          <div style={{ color: "#f0f6fc", fontSize: 15, fontWeight: 600 }}>Hermes AI Copilot</div>
          <div style={{ color: "#8b949e", fontSize: 11 }}>Read-only AI assistant · Never executes trades</div>
        </div>
      </div>

      {/* Messages */}
      <div style={{ flex: 1, overflowY: "auto", padding: "20px 24px" }}>
        {messages.length === 0 && (
          <div style={{ maxWidth: 600, margin: "60px auto 0" }}>
            <div style={{ textAlign: "center", marginBottom: 30 }}>
              <div style={{ fontSize: 40, marginBottom: 8 }}>🤖</div>
              <div style={{ color: "#f0f6fc", fontSize: 20, fontWeight: 600 }}>Hello, I'm Hermes</div>
              <div style={{ color: "#8b949e", fontSize: 14, marginTop: 6 }}>
                Your AI trading assistant. Ask me anything about your trading system.
              </div>
            </div>
            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
              {STARTER_SUGGESTIONS.map((s, i) => (
                <button key={i} onClick={() => send(s)}
                  style={{
                    padding: "10px 14px", borderRadius: 8,
                    border: "1px solid #30363d", background: "#161b22",
                    color: "#c9d1d9", fontSize: 13, textAlign: "left",
                    cursor: "pointer", lineHeight: 1.4,
                  }}
                >{s}</button>
              ))}
            </div>
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} style={{ maxWidth: 700, margin: "0 auto 16px" }}>
            {msg.role === "user" ? (
              <div style={{ display: "flex", justifyContent: "flex-end" }}>
                <div style={{
                  background: "#238636", color: "#fff", padding: "10px 16px",
                  borderRadius: 16, borderBottomRightRadius: 4, fontSize: 14,
                  maxWidth: "80%",
                }}>
                  {msg.content}
                </div>
              </div>
            ) : (
              <div>
                <div style={{
                  background: "#161b22", border: "1px solid #30363d",
                  padding: "14px 18px", borderRadius: 16, borderBottomLeftRadius: 4,
                  fontSize: 14, color: "#c9d1d9", lineHeight: 1.6,
                }}>
                  {msg.content.split("\n").map((line, j) => {
                    const parts = line.split(/(\*\*.*?\*\*)/g);
                    return (
                      <div key={j} style={{ marginBottom: line ? 4 : 0 }}>
                        {parts.map((p, k) =>
                          p.startsWith("**") && p.endsWith("**") ? (
                            <strong key={k} style={{ color: "#f0f6fc" }}>{p.slice(2, -2)}</strong>
                          ) : (
                            <span key={k}>{p}</span>
                          )
                        )}
                      </div>
                    );
                  })}
                </div>

                {/* Tool badge */}
                {msg.tool && (
                  <div style={{ marginTop: 6, display: "flex", gap: 6 }}>
                    <span style={{
                      fontSize: 10, padding: "2px 8px", borderRadius: 10,
                      background: "#1f2937", color: "#58a6ff", border: "1px solid #30363d",
                    }}>
                      🔧 {msg.tool}
                    </span>
                    {msg.sources?.map((s, j) => (
                      <span key={j} style={{
                        fontSize: 10, padding: "2px 8px", borderRadius: 10,
                        background: "#1f2937", color: "#7ee787", border: "1px solid #30363d",
                      }}>
                        📊 {s}
                      </span>
                    ))}
                  </div>
                )}

                {/* Suggestions */}
                {msg.suggestions && msg.suggestions.length > 0 && (
                  <div style={{ marginTop: 8, display: "flex", flexWrap: "wrap", gap: 6 }}>
                    {msg.suggestions.map((s, j) => (
                      <button key={j} onClick={() => send(s)}
                        style={{
                          fontSize: 11, padding: "4px 10px", borderRadius: 12,
                          border: "1px solid #30363d", background: "#0d1117",
                          color: "#58a6ff", cursor: "pointer",
                        }}
                      >{s}</button>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div style={{ maxWidth: 700, margin: "0 auto" }}>
            <div style={{
              background: "#161b22", border: "1px solid #30363d",
              padding: "14px 18px", borderRadius: 16, display: "inline-block",
            }}>
              <span style={{ color: "#8b949e", fontSize: 14 }}>Hermes is thinking...</span>
            </div>
          </div>
        )}

        <div ref={messagesEndRef} />
      </div>

      {/* Input */}
      <div style={{ padding: "16px 24px", borderTop: "1px solid #21262d" }}>
        <div style={{ maxWidth: 700, margin: "0 auto", display: "flex", gap: 8 }}>
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !e.shiftKey && send()}
            placeholder="Ask Hermes anything..."
            disabled={loading}
            style={{
              flex: 1, padding: "12px 16px", borderRadius: 12,
              border: "1px solid #30363d", background: "#0d1117",
              color: "#c9d1d9", fontSize: 14, outline: "none",
            }}
          />
          <button
            onClick={() => send()}
            disabled={loading || !input.trim()}
            style={{
              padding: "12px 20px", borderRadius: 12, border: "none",
              background: loading ? "#21262d" : "#238636",
              color: loading ? "#484f58" : "#fff", fontSize: 14,
              cursor: loading ? "wait" : "pointer", fontWeight: 600,
            }}
          >
            {loading ? "..." : "Send"}
          </button>
        </div>
        <div style={{ maxWidth: 700, margin: "6px auto 0", color: "#484f58", fontSize: 11, textAlign: "center" }}>
          Hermes is read-only — it will never place trades or modify your system
        </div>
      </div>
    </div>
  );
}
