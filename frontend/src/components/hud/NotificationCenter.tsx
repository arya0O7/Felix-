/* Notification Center — slide-out panel with categories and filtering. */

import { useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useHermesStore } from "../../store/hermesStore";

const CATEGORIES = ["all", "ai", "market", "broker", "risk", "research", "infra", "system"] as const;
const CATEGORY_ICONS: Record<string, string> = {
  all: "📋", ai: "🤖", market: "📊", broker: "🔌", risk: "🛡️", research: "🔬", infra: "⚙️", system: "🖥️",
};
const PRIORITY_COLOR: Record<string, string> = {
  low: "var(--jarvis-text-dim)", medium: "var(--jarvis-cyan)",
  high: "var(--jarvis-orange)", critical: "var(--jarvis-red)",
};

interface Props {
  open: boolean;
  onClose: () => void;
}

export default function NotificationCenter({ open, onClose }: Props) {
  const [filter, setFilter] = useState<string>("all");
  const notifications = useHermesStore((s) => s.notifications);
  const markRead = useHermesStore((s) => s.markRead);

  const filtered = filter === "all" ? notifications : notifications.filter((n) => n.category === filter);

  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            onClick={onClose}
            style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.4)", zIndex: 200 }}
          />
          <motion.div
            initial={{ x: "100%" }} animate={{ x: 0 }} exit={{ x: "100%" }}
            transition={{ type: "spring", stiffness: 300, damping: 30 }}
            style={{
              position: "fixed", right: 0, top: 0, bottom: 0, width: 380,
              background: "rgba(0,15,30,0.95)", borderLeft: "1px solid rgba(0,212,255,0.2)",
              zIndex: 201, display: "flex", flexDirection: "column",
            }}
          >
            <div style={{
              padding: "12px 16px",
              borderBottom: "1px solid rgba(0,212,255,0.12)",
              display: "flex", alignItems: "center",
            }}>
              <span style={{
                fontFamily: "'Orbitron', sans-serif", fontSize: 11,
                color: "var(--jarvis-cyan)", letterSpacing: 2, flex: 1,
              }}>NOTIFICATIONS</span>
              <button onClick={onClose} style={{ background: "none", border: "none", color: "var(--jarvis-text-dim)", cursor: "pointer", fontSize: 16 }}>×</button>
            </div>

            {/* Category filters */}
            <div style={{ padding: "6px 12px", display: "flex", gap: 4, flexWrap: "wrap" }}>
              {CATEGORIES.map((cat) => (
                <button key={cat} onClick={() => setFilter(cat)}
                  style={{
                    padding: "3px 8px", fontSize: 9, border: "1px solid",
                    borderColor: filter === cat ? "var(--jarvis-cyan)" : "rgba(0,212,255,0.1)",
                    background: filter === cat ? "rgba(0,212,255,0.1)" : "transparent",
                    color: filter === cat ? "var(--jarvis-cyan)" : "var(--jarvis-text-dim)",
                    cursor: "pointer", letterSpacing: 1,
                  }}>
                  {CATEGORY_ICONS[cat]} {cat.toUpperCase()}
                </button>
              ))}
            </div>

            {/* Notification list */}
            <div style={{ flex: 1, overflowY: "auto" }}>
              {filtered.length === 0 && (
                <div style={{ padding: 20, textAlign: "center", color: "var(--jarvis-text-dim)", fontSize: 11 }}>
                  No notifications
                </div>
              )}
              {filtered.map((n) => (
                <div
                  key={n.id}
                  onClick={() => markRead(n.id)}
                  style={{
                    padding: "8px 16px", borderBottom: "1px solid rgba(0,212,255,0.05)",
                    cursor: "pointer",
                    background: n.read ? "transparent" : "rgba(0,212,255,0.03)",
                    borderLeft: `3px solid ${PRIORITY_COLOR[n.priority]}`,
                  }}
                >
                  <div style={{ display: "flex", alignItems: "center", gap: 6, marginBottom: 2 }}>
                    <span style={{ fontSize: 9, color: PRIORITY_COLOR[n.priority], letterSpacing: 1 }}>{n.priority.toUpperCase()}</span>
                    <span style={{ fontSize: 9, color: "var(--jarvis-text-dim)" }}>{CATEGORY_ICONS[n.category]}</span>
                    <span style={{ fontSize: 9, color: "var(--jarvis-text-dim)", marginLeft: "auto" }}>
                      {new Date(n.timestamp).toLocaleTimeString()}
                    </span>
                  </div>
                  <div style={{ fontSize: 12, color: "var(--jarvis-text)", fontWeight: 600 }}>{n.title}</div>
                  <div style={{ fontSize: 11, color: "var(--jarvis-text-dim)", marginTop: 2 }}>{n.message}</div>
                </div>
              ))}
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}
