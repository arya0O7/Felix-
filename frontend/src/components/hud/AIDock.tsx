/* AI Dock — persistent right-edge copilot panel. */

import { useState, useRef, useEffect } from "react";
import { motion } from "framer-motion";
import { authFetch } from "../../lib/http";

type AIStatus = "idle" | "thinking" | "retrieving" | "analyzing" | "offline";

interface Message {
  role: "user" | "assistant";
  content: string;
  tool?: string;
}

const QUICK_ACTIONS = [
  "Show portfolio health",
  "Explain today's trades",
  "Market overview",
  "Risk status",
  "Run diagnostics",
];

const STATUS_COLORS: Record<AIStatus, string> = {
  idle: "var(--jarvis-green)",
  thinking: "var(--jarvis-cyan)",
  retrieving: "var(--jarvis-yellow)",
  analyzing: "#C39BD3",
  offline: "var(--jarvis-red)",
};

export default function AIDock() {
  const [expanded, setExpanded] = useState(false);
  const [status, setStatus] = useState<AIStatus>("idle");
  const [provider] = useState<string>("Hermes X Ai");
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [tool, setTool] = useState<string | null>(null);
  const messagesEndRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  useEffect(() => {
    const handleKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.shiftKey && e.key === "H") {
        e.preventDefault();
        setExpanded((v) => !v);
      }
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, []);

  const send = async (text?: string) => {
    const msg = text || input.trim();
    if (!msg) return;
    setMessages((prev) => [...prev, { role: "user", content: msg }]);
    setInput("");
    setStatus("thinking");
    setTool("Trade Search");

    try {
      const res = await authFetch("/api/v1/copilot/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: msg }),
      });
      const data = await res.json();
      setTool(data.tool_used || null);
      setMessages((prev) => [...prev, { role: "assistant", content: data.message || "No response.", tool: data.tool_used }]);
    } catch {
      setMessages((prev) => [...prev, { role: "assistant", content: "Connection error. Backend offline." }]);
    } finally {
      setStatus("idle");
      setTool(null);
    }
  };

  return (
    <>
      {/* Collapsed button */}
      <motion.div
        initial={false}
        animate={{ width: expanded ? 420 : 72 }}
        transition={{ type: "spring", stiffness: 300, damping: 30 }}
        style={{
          position: "fixed", right: 0, top: 48, bottom: 28, zIndex: 100,
          background: "rgba(0,15,30,0.85)",
          borderLeft: "1px solid rgba(0,212,255,0.15)",
          backdropFilter: "blur(12px)",
          display: "flex", flexDirection: "column", overflow: "hidden",
        }}
      >
        {/* Collapsed header */}
        {!expanded && (
          <div style={{
            width: 72, display: "flex", flexDirection: "column",
            alignItems: "center", padding: "16px 0", gap: 12,
            cursor: "pointer",
          }} onClick={() => setExpanded(true)}>
            {/* Avatar */}
            <div style={{
              width: 44, height: 44, borderRadius: "50%",
              background: "rgba(0,212,255,0.1)",
              border: "2px solid var(--jarvis-cyan)",
              display: "flex", alignItems: "center", justifyContent: "center",
              fontSize: 20,
              animation: status === "thinking" ? "pulse-glow 1s infinite" : "none",
            }}>
              🤖
            </div>
            {/* Status dot */}
            <div style={{
              width: 8, height: 8, borderRadius: "50%",
              background: STATUS_COLORS[status],
              boxShadow: `0 0 6px ${STATUS_COLORS[status]}`,
            }} />
            <span style={{
              writingMode: "vertical-rl", fontSize: 9,
              color: "var(--jarvis-text-dim)", letterSpacing: 2,
              fontFamily: "'Orbitron', sans-serif",
            }}>HERMES</span>
          </div>
        )}

        {/* Expanded panel */}
        {expanded && (
          <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
            {/* Header */}
            <div style={{
              padding: "10px 16px",
              borderBottom: "1px solid rgba(0,212,255,0.12)",
              display: "flex", alignItems: "center", gap: 8,
            }}>
              <span style={{
                fontFamily: "'Orbitron', sans-serif", fontSize: 11,
                color: "var(--jarvis-cyan)", letterSpacing: 2, flex: 1,
              }}>HERMES AI</span>
              <span style={{
                fontSize: 9, padding: "2px 6px", borderRadius: 3,
                background: `${STATUS_COLORS[status]}15`,
                color: STATUS_COLORS[status],
              }}>{status.toUpperCase()}</span>
              <span style={{
                fontSize: 9, color: "var(--jarvis-text-dim)",
                letterSpacing: 1,
              }}>{provider}</span>
              <button onClick={() => setExpanded(false)}
                style={{ background: "none", border: "none", color: "var(--jarvis-text-dim)", cursor: "pointer", fontSize: 14 }}>×</button>
            </div>

            {/* Active tool */}
            {tool && (
              <div style={{
                padding: "4px 16px", fontSize: 10,
                color: "var(--jarvis-cyan)", background: "rgba(0,212,255,0.05)",
                borderBottom: "1px solid rgba(0,212,255,0.1)",
                display: "flex", alignItems: "center", gap: 6,
              }}>
                <span style={{ animation: "pulse-glow 1s infinite" }}>●</span>
                Using: {tool}
              </div>
            )}

            {/* Messages */}
            <div style={{ flex: 1, overflowY: "auto", padding: "8px 12px" }}>
              {messages.length === 0 && (
                <div style={{ padding: "20px 8px" }}>
                  <div style={{ fontSize: 11, color: "var(--jarvis-text-dim)", marginBottom: 12, letterSpacing: 1 }}>
                    Quick Actions
                  </div>
                  {QUICK_ACTIONS.map((action) => (
                    <button key={action} onClick={() => send(action)}
                      style={{
                        display: "block", width: "100%", textAlign: "left",
                        padding: "6px 10px", marginBottom: 4,
                        background: "rgba(0,212,255,0.05)",
                        border: "1px solid rgba(0,212,255,0.1)",
                        color: "var(--jarvis-text)", fontSize: 11,
                        cursor: "pointer", borderRadius: 2,
                      }}>
                      {action}
                    </button>
                  ))}
                </div>
              )}
              {messages.map((m, i) => (
                <div key={i} style={{
                  marginBottom: 8,
                  textAlign: m.role === "user" ? "right" : "left",
                }}>
                  <div style={{
                    display: "inline-block",
                    padding: "6px 10px",
                    background: m.role === "user" ? "rgba(0,212,255,0.1)" : "rgba(0,20,40,0.6)",
                    border: `1px solid ${m.role === "user" ? "rgba(0,212,255,0.2)" : "rgba(0,212,255,0.1)"}`,
                    color: "var(--jarvis-text)", fontSize: 11,
                    maxWidth: "90%", textAlign: "left",
                    lineHeight: 1.4, whiteSpace: "pre-wrap",
                  }}>
                    {m.content}
                    {m.tool && (
                      <div style={{ fontSize: 9, color: "var(--jarvis-cyan)", marginTop: 4, opacity: 0.7 }}>
                        🔧 {m.tool}
                      </div>
                    )}
                  </div>
                </div>
              ))}
              <div ref={messagesEndRef} />
            </div>

            {/* Input */}
            <div style={{
              padding: "8px 12px",
              borderTop: "1px solid rgba(0,212,255,0.12)",
              display: "flex", gap: 6,
            }}>
              <input value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && send()}
                placeholder="Ask Hermes..."
                style={{
                  flex: 1, padding: "6px 10px", fontSize: 11,
                  background: "rgba(0,10,20,0.5)",
                  border: "1px solid rgba(0,212,255,0.15)",
                  color: "var(--jarvis-text)",
                  fontFamily: "'Share Tech Mono', monospace",
                  outline: "none",
                }} />
              <button onClick={() => send()}
                style={{
                  padding: "6px 12px",
                  background: status === "thinking" ? "rgba(0,212,255,0.1)" : "rgba(0,212,255,0.2)",
                  border: "1px solid rgba(0,212,255,0.3)",
                  color: "var(--jarvis-cyan)", fontSize: 11, cursor: "pointer",
                }}>
                {status === "thinking" ? "..." : "⏎"}
              </button>
            </div>
          </div>
        )}
      </motion.div>
    </>
  );
}
