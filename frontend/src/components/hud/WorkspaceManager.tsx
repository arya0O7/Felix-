/* Workspace Manager — save/switch between workspace configurations. */

import { useState, useEffect } from "react";
import { useHermesStore, type Page } from "../../store/hermesStore";

interface Workspace {
  id: string;
  name: string;
  icon: string;
  page: Page;
}

const WORKSPACES: Workspace[] = [
  { id: "overview", name: "Overview", icon: "◈", page: "dashboard" },
  { id: "charts", name: "Charts", icon: "📈", page: "charts" },
  { id: "markets", name: "Markets", icon: "📊", page: "knowledge-graph" },
  { id: "broker", name: "Broker", icon: "🔌", page: "broker" },
  { id: "copilot", name: "Copilot", icon: "🤖", page: "copilot" },
  { id: "research", name: "Research", icon: "🔬", page: "research" },
];

export default function WorkspaceManager() {
  const currentPage = useHermesStore((s) => s.page);
  const setPage = useHermesStore((s) => s.setPage);
  const [activeWs, setActiveWs] = useState("overview");

  const handleClick = (ws: Workspace) => {
    setActiveWs(ws.id);
    setPage(ws.page);
  };

  // Sync active workspace with current page
  useEffect(() => {
    const match = WORKSPACES.find((w) => w.page === currentPage);
    if (match) setActiveWs(match.id);
  }, [currentPage]);

  return (
    <div style={{
      display: "flex", gap: 2, padding: "4px 0",
    }}>
      {WORKSPACES.map((ws) => {
        const active = activeWs === ws.id;
        return (
          <button key={ws.id}
            onClick={() => handleClick(ws)}
            style={{
              padding: "4px 12px", fontSize: 10,
              fontFamily: "'Orbitron', sans-serif",
              letterSpacing: 1,
              border: active ? "1px solid rgba(0,212,255,0.3)" : "1px solid transparent",
              background: active ? "rgba(0,212,255,0.08)" : "transparent",
              color: active ? "var(--jarvis-cyan)" : "var(--jarvis-text-dim)",
              cursor: "pointer",
              boxShadow: active ? "0 0 8px rgba(0,212,255,0.1)" : "none",
              transition: "all 0.2s",
            }}
          >
            {ws.icon} {ws.name}
          </button>
        );
      })}
    </div>
  );
}
