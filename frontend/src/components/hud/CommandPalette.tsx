/* Global Command Palette — Cmd+K / Ctrl+K */

import { useState, useEffect, useRef } from "react";

interface Props {
  open: boolean;
  onClose: () => void;
  onCommand: (cmd: string) => void;
}

const COMMANDS = [
  { id: "situation", label: "AI Situation Center", icon: "📡", keywords: "situation overview market regime" },
  { id: "market", label: "Market Radar", icon: "📊", keywords: "market instruments watchlist symbols" },
  { id: "knowledge", label: "Knowledge Galaxy", icon: "🌌", keywords: "knowledge graph search concepts" },
  { id: "decisions", label: "Decision Intelligence", icon: "🧠", keywords: "decisions trades strategy pipeline" },
  { id: "portfolio", label: "Portfolio Overview", icon: "💰", keywords: "portfolio exposure allocation pnl" },
  { id: "risk", label: "Risk Dashboard", icon: "🛡️", keywords: "risk drawdown committee rejection" },
  { id: "broker", label: "XM Broker Status", icon: "🔌", keywords: "broker mt5 connection account" },
  { id: "copilot", label: "Open Copilot", icon: "🤖", keywords: "ai copilot chat assistant hermes" },

  { id: "research", label: "Quant Research Lab", icon: "🔬", keywords: "research experiments benchmark strategy comparison" },
  { id: "diagnostics", label: "System Diagnostics", icon: "⚙️", keywords: "system health diagnostics infra" },
  { id: "workflows", label: "Automation Workflows", icon: "🔄", keywords: "workflow automation scheduled" },
  { id: "notifications", label: "Notification Center", icon: "🔔", keywords: "notifications alerts messages" },
  { id: "mission", label: "Mission Control", icon: "🛰️", keywords: "mission control ops monitoring" },
];

export default function CommandPalette({ open, onClose, onCommand }: Props) {
  const [query, setQuery] = useState("");
  const [selected, setSelected] = useState(0);
  const inputRef = useRef<HTMLInputElement>(null);

  useEffect(() => {
    if (open) {
      setQuery("");
      setSelected(0);
      setTimeout(() => inputRef.current?.focus(), 50);
    }
  }, [open]);

  useEffect(() => {
    const handleKey = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") {
        e.preventDefault();
        open ? onClose() : onCommand("palette:toggle");
      }
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", handleKey);
    return () => window.removeEventListener("keydown", handleKey);
  }, [open, onClose, onCommand]);

  const filtered = COMMANDS.filter(
    (c) => c.label.toLowerCase().includes(query.toLowerCase()) ||
           c.keywords.includes(query.toLowerCase())
  );

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "ArrowDown") { e.preventDefault(); setSelected((s) => Math.min(s + 1, filtered.length - 1)); }
    else if (e.key === "ArrowUp") { e.preventDefault(); setSelected((s) => Math.max(s - 1, 0)); }
    else if (e.key === "Enter" && filtered[selected]) {
      onCommand(filtered[selected].id);
      onClose();
    }
  };

  if (!open) return null;

  return (
    <div style={{
      position: "fixed", inset: 0, zIndex: 9999,
      background: "rgba(0,0,0,0.6)", backdropFilter: "blur(4px)",
      display: "flex", justifyContent: "center", alignItems: "flex-start",
      paddingTop: "15vh",
    }} onClick={onClose}>
      <div
        style={{
          width: 520, background: "rgba(0,15,30,0.95)", border: "1px solid rgba(0,212,255,0.3)",
          backdropFilter: "blur(12px)", boxShadow: "0 0 60px rgba(0,212,255,0.1)",
        }}
        onClick={(e) => e.stopPropagation()}
      >
        <input
          ref={inputRef}
          value={query}
          onChange={(e) => { setQuery(e.target.value); setSelected(0); }}
          onKeyDown={handleKeyDown}
          placeholder="Ask Hermes anything..."
          style={{
            width: "100%", padding: "16px 20px", fontSize: 15,
            background: "transparent", border: "none", borderBottom: "1px solid rgba(0,212,255,0.15)",
            color: "var(--jarvis-text)", fontFamily: "'Share Tech Mono', monospace",
            outline: "none",
          }}
        />
        <div style={{ maxHeight: 350, overflowY: "auto" }}>
          {filtered.map((cmd, i) => (
            <div
              key={cmd.id}
              onClick={() => { onCommand(cmd.id); onClose(); }}
              style={{
                padding: "10px 20px", display: "flex", alignItems: "center", gap: 12,
                cursor: "pointer",
                background: i === selected ? "rgba(0,212,255,0.1)" : "transparent",
                borderLeft: i === selected ? "2px solid var(--jarvis-cyan)" : "2px solid transparent",
                transition: "all 0.15s",
              }}
            >
              <span style={{ fontSize: 16 }}>{cmd.icon}</span>
              <span style={{ color: "var(--jarvis-text)", fontSize: 14 }}>{cmd.label}</span>
              <span style={{ marginLeft: "auto", fontSize: 10, color: "var(--jarvis-text-dim)", letterSpacing: 1 }}>
                ⏎
              </span>
            </div>
          ))}
        </div>
        <div style={{ padding: "6px 20px", borderTop: "1px solid rgba(0,212,255,0.1)", fontSize: 10, color: "var(--jarvis-text-dim)", display: "flex", gap: 16 }}>
          <span>↑↓ navigate</span>
          <span>⏎ select</span>
          <span>esc close</span>
          <span style={{ marginLeft: "auto" }}>⌘K toggle</span>
        </div>
      </div>
    </div>
  );
}
