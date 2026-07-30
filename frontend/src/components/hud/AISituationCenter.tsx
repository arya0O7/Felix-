/* AI Situation Center — real-time market + platform status panel with Scan Button. */

import { useState } from "react";
import { motion } from "framer-motion";
import { useHermesStore } from "../../store/hermesStore";

export default function AISituationCenter() {
  const isScanning = useHermesStore((s) => s.isScanning);
  const toggleScanning = useHermesStore((s) => s.toggleScanning);

  const [data] = useState({
    regime: "Bullish",
    regimeConf: 78,
    topSymbol: "XAUUSD",
    activeScenario: "Breakout Pullback",
    riskUtil: 32,
    dailyPnl: 0,
    brokerStatus: "connected",
    aiConfidence: 87,
    nextEvent: "CPI Release — 13:30 UTC",
    suggestedAction: "Monitor XAUUSD breakout above $2,450",
  });

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
      {/* Situation Header */}
      <div
        style={{
          background: "rgba(0,15,30,0.6)",
          border: "1px solid rgba(0,212,255,0.15)",
          padding: "10px 16px",
          display: "flex",
          gap: 20,
          alignItems: "center",
          flexWrap: "wrap",
          justifyContent: "space-between",
        }}
      >
        <div style={{ display: "flex", alignItems: "center", gap: 20, flexWrap: "wrap" }}>
          <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
            <div
              style={{
                width: 8,
                height: 8,
                borderRadius: "50%",
                background: isScanning ? "var(--jarvis-green)" : "var(--jarvis-cyan)",
                boxShadow: isScanning ? "0 0 10px var(--jarvis-green)" : "0 0 4px var(--jarvis-cyan)",
                animation: isScanning ? "pulse-glow 1s infinite" : "none",
              }}
            />
            <span
              style={{
                fontSize: 10,
                color: "var(--jarvis-cyan)",
                letterSpacing: 2,
                fontFamily: "'Orbitron', sans-serif",
                fontWeight: 700,
              }}
            >
              CURRENT SITUATION
            </span>
          </div>

          <SITag label="REGIME" value={data.regime} color="var(--jarvis-cyan)" />
          <SITag label="SYMBOL" value={data.topSymbol} color="var(--jarvis-cyan)" />
          <SITag label="SCENARIO" value={data.activeScenario} color="var(--jarvis-cyan)" />
          <SITag
            label="RISK"
            value={`${data.riskUtil}%`}
            color={data.riskUtil > 70 ? "var(--jarvis-orange)" : "var(--jarvis-green)"}
          />
          <SITag label="AI CONF" value={`${data.aiConfidence}%`} color="var(--jarvis-cyan)" />
          <SITag label="NEXT EVENT" value={data.nextEvent} color="var(--jarvis-yellow)" />
        </div>

        {/* SCAN BUTTON */}
        <motion.button
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          onClick={toggleScanning}
          style={{
            padding: "8px 18px",
            fontSize: 11,
            fontFamily: "'Orbitron', sans-serif",
            fontWeight: 800,
            letterSpacing: 2,
            background: isScanning
              ? "linear-gradient(135deg, rgba(255,0,68,0.25) 0%, rgba(180,0,40,0.5) 100%)"
              : "linear-gradient(135deg, rgba(0,255,136,0.3) 0%, rgba(0,180,100,0.5) 100%)",
            border: `1px solid ${isScanning ? "rgba(255,0,68,0.6)" : "rgba(0,255,136,0.7)"}`,
            color: isScanning ? "var(--jarvis-red)" : "var(--jarvis-green)",
            borderRadius: 4,
            cursor: "pointer",
            boxShadow: isScanning ? "0 0 14px rgba(255,0,68,0.4)" : "0 0 16px rgba(0,255,136,0.4)",
            display: "flex",
            alignItems: "center",
            gap: 8,
          }}
        >
          <span style={{ fontSize: 13 }}>{isScanning ? "⏹️" : "⚡"}</span>
          <span>{isScanning ? "STOP SCANNING" : "SCAN MARKET NOW"}</span>
        </motion.button>
      </div>

      {/* Suggested Action Bar */}
      <div
        style={{
          background: "rgba(0,212,255,0.05)",
          border: "1px solid rgba(0,212,255,0.12)",
          padding: "6px 14px",
          fontSize: 11,
          color: "var(--jarvis-cyan)",
          display: "flex",
          alignItems: "center",
          gap: 8,
        }}
      >
        <span style={{ opacity: 0.6 }}>💡</span>
        <span>{data.suggestedAction}</span>
      </div>
    </div>
  );
}

function SITag({ label, value, color }: { label: string; value: string; color: string }) {
  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 1 }}>
      <span style={{ fontSize: 8, color: "var(--jarvis-text-dim)", letterSpacing: 1.5 }}>{label}</span>
      <span style={{ fontSize: 12, color, fontFamily: "'Share Tech Mono', monospace" }}>{value}</span>
    </div>
  );
}
