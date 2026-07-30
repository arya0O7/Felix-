/* J.A.R.V.I.S. HUD Shell v2.0 — wraps the entire application. */

import { useState, useEffect, type ReactNode } from "react";
import { motion, AnimatePresence } from "framer-motion";
import WorkspaceManager from "./WorkspaceManager";
import KronosHeaderBadge from "./KronosHeaderBadge";

type Page = "dashboard" | "knowledge-graph" | "broker" | "copilot";

interface Props {
  children: ReactNode;
  currentPage: Page;
}

export default function HudShell({ children, currentPage }: Props) {
  const [clock, setClock] = useState("");
  const [uptime, setUptime] = useState(0);

  useEffect(() => {
    const t = setInterval(() => {
      const now = new Date();
      setClock(now.toISOString().slice(11, 23) + " UTC");
      setUptime((u) => u + 1);
    }, 1000);
    return () => clearInterval(t);
  }, []);

  const fmtUptime = (s: number) => {
    const h = String(Math.floor(s / 3600)).padStart(2, "0");
    const m = String(Math.floor((s % 3600) / 60)).padStart(2, "0");
    const sec = String(s % 60).padStart(2, "0");
    return `${h}:${m}:${sec}`;
  };

  return (
    <div style={{
      width: "100vw", height: "100vh",
      background: "radial-gradient(ellipse at center, #0d0d2b 0%, #0a0a1a 50%, #050510 100%)",
      position: "relative", overflow: "hidden", display: "flex", flexDirection: "column",
    }}>
      {/* Grid background */}
      <div style={{
        position: "absolute", inset: 0,
        backgroundImage: `
          linear-gradient(rgba(0,212,255,0.03) 1px, transparent 1px),
          linear-gradient(90deg, rgba(0,212,255,0.03) 1px, transparent 1px)
        `,
        backgroundSize: "60px 60px",
        pointerEvents: "none",
      }} />

      {/* Scan line */}
      <div style={{
        position: "absolute", inset: 0,
        background: "linear-gradient(transparent 50%, rgba(0,212,255,0.02) 50%)",
        backgroundSize: "100% 4px",
        animation: "scanline 8s linear infinite",
        pointerEvents: "none",
      }} />

      {/* Top HUD bar */}
      <header style={{
        height: 44,
        background: "rgba(0,20,40,0.7)",
        borderBottom: "1px solid rgba(0,212,255,0.2)",
        display: "flex", alignItems: "center", padding: "0 16px",
        gap: 16, zIndex: 10, backdropFilter: "blur(8px)",
      }}>
        {/* Brand */}
        <span style={{
          fontFamily: "'Orbitron', sans-serif", fontWeight: 900, fontSize: 16,
          color: "var(--jarvis-cyan)", textShadow: "var(--jarvis-glow-cyan)",
          letterSpacing: 3,
        }}>
          HERMES X
        </span>

        <div style={{ width: 1, height: 20, background: "rgba(0,212,255,0.2)" }} />

        {/* Workspace manager */}
        <WorkspaceManager />

        <div style={{ width: 1, height: 20, background: "rgba(0,212,255,0.2)" }} />

        {/* Kronos FM Indicator */}
        <KronosHeaderBadge />

        {/* Spacer */}
        <div style={{ flex: 1 }} />

        {/* Command palette hint */}
        <button onClick={() => {
          window.dispatchEvent(new KeyboardEvent("keydown", { key: "k", metaKey: true }));
        }}
          style={{
            display: "flex", alignItems: "center", gap: 6,
            padding: "3px 10px", fontSize: 10,
            background: "rgba(0,10,20,0.5)",
            border: "1px solid rgba(0,212,255,0.15)",
            color: "var(--jarvis-text-dim)", cursor: "pointer",
            fontFamily: "'Share Tech Mono', monospace",
          }}>
          <span style={{ opacity: 0.6 }}>⌘K</span>
          <span>Search</span>
        </button>

        {/* Status indicator */}
        <div style={{ display: "flex", alignItems: "center", gap: 6 }}>
          <div style={{
            width: 6, height: 6, borderRadius: "50%",
            background: "var(--jarvis-green)",
            boxShadow: "0 0 6px var(--jarvis-green)",
            animation: "pulse-glow 2s infinite",
          }} />
          <span style={{ fontSize: 9, color: "var(--jarvis-green)", letterSpacing: 1 }}>
            ONLINE
          </span>
        </div>

        {/* Clock */}
        <span style={{
          fontSize: 10, color: "var(--jarvis-text-dim)",
          fontFamily: "'Share Tech Mono', monospace", letterSpacing: 1,
        }}>
          {clock}
        </span>
      </header>

      {/* Content — AI Dock reserves 72px on right */}
      <main style={{ flex: 1, position: "relative", overflow: "hidden", marginRight: 72 }}>
        <AnimatePresence mode="wait">
          <motion.div
            key={currentPage}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -8 }}
            transition={{ duration: 0.25 }}
            style={{ width: "100%", height: "100%" }}
          >
            {children}
          </motion.div>
        </AnimatePresence>
      </main>

      {/* Bottom HUD bar */}
      <footer style={{
        height: 24,
        background: "rgba(0,20,40,0.7)",
        borderTop: "1px solid rgba(0,212,255,0.15)",
        display: "flex", alignItems: "center", padding: "0 16px",
        gap: 20, zIndex: 10, paddingRight: 90,
      }}>
        <span style={{ fontSize: 9, color: "var(--jarvis-cyan)", letterSpacing: 2 }}>
          STATUS: <span style={{ color: "var(--jarvis-green)" }}>NOMINAL</span>
        </span>
        <span style={{ fontSize: 9, color: "var(--jarvis-text-dim)" }}>
          UP: {fmtUptime(uptime)}
        </span>
        <span style={{ fontSize: 9, color: "var(--jarvis-text-dim)" }}>
          v22.4
        </span>
        <div style={{ flex: 1 }} />
        <span style={{ fontSize: 9, color: "var(--jarvis-text-dim)" }}>
          AI PLATFORM ACTIVE
        </span>
        <span style={{ fontSize: 9, color: "var(--jarvis-text-dim)" }}>
          ⌘K COMMAND PALETTE
        </span>
      </footer>
    </div>
  );
}
