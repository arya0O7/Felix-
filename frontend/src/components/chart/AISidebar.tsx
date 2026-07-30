/* AI Sidebar — synchronized with chart, shows context & scanning findings for selected symbol. */

import { useState } from "react";
import { useHermesStore } from "../../store/hermesStore";

interface Props {
  symbol: string;
}

interface Insight {
  label: string;
  value: string;
  color: string;
}

export default function AISidebar({ symbol }: Props) {
  const [tab, setTab] = useState<"situation" | "evidence" | "decisions" | "ai">("situation");
  const isScanning = useHermesStore((s) => s.isScanning);
  const toggleScanning = useHermesStore((s) => s.toggleScanning);

  const insights: Insight[] = [
    { label: "Trend", value: isScanning ? "Bullish" : "Streaming", color: "var(--jarvis-green)" },
    { label: "Regime", value: isScanning ? "Strong Trend" : "Live Price", color: "var(--jarvis-cyan)" },
    { label: "Session", value: "London / NY", color: "var(--jarvis-cyan)" },
    { label: "Volatility", value: "Normal", color: "var(--jarvis-green)" },
    { label: "Evidence", value: isScanning ? "87%" : "Paused", color: isScanning ? "var(--jarvis-cyan)" : "var(--jarvis-text-dim)" },
    { label: "Risk Score", value: isScanning ? "32%" : "N/A", color: isScanning ? "var(--jarvis-green)" : "var(--jarvis-text-dim)" },
  ];

  const evidenceItems = [
    { name: "Market Structure", strength: 85, direction: "bullish", confidence: 90 },
    { name: "Order Block", strength: 72, direction: "bullish", confidence: 78 },
    { name: "FVG", strength: 68, direction: "bullish", confidence: 65 },
    { name: "Liquidity Sweep", strength: 81, direction: "bullish", confidence: 88 },
  ];

  const tabs = [
    { id: "situation" as const, label: "Situation" },
    { id: "evidence" as const, label: "Evidence" },
    { id: "decisions" as const, label: "Decisions" },
    { id: "ai" as const, label: "AI" },
  ];

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100%" }}>
      {/* Symbol header */}
      <div
        style={{
          padding: "8px 10px",
          borderBottom: "1px solid rgba(0,212,255,0.1)",
          fontFamily: "'Orbitron', sans-serif",
          fontSize: 11,
          color: "var(--jarvis-cyan)",
          letterSpacing: 2,
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <span>{symbol}</span>
        <span
          style={{
            fontSize: 9,
            padding: "1px 6px",
            borderRadius: 2,
            background: isScanning ? "rgba(0,255,136,0.15)" : "rgba(0,212,255,0.1)",
            color: isScanning ? "#00ff88" : "var(--jarvis-cyan)",
            border: isScanning ? "1px solid #00ff88" : "1px solid rgba(0,212,255,0.2)",
          }}
        >
          {isScanning ? "● SCANNING" : "● LIVE DATA"}
        </span>
      </div>

      {/* Scanner Control Status Banner */}
      {!isScanning && (
        <div
          style={{
            padding: "8px 10px",
            background: "rgba(0,212,255,0.05)",
            borderBottom: "1px solid rgba(0,212,255,0.1)",
            fontSize: 10,
            color: "var(--jarvis-text-dim)",
          }}
        >
          <div style={{ color: "var(--jarvis-cyan)", fontWeight: "bold", marginBottom: 3 }}>
            SCANNER IS OFF
          </div>
          <div>Displaying live market prices & candles only.</div>
          <button
            onClick={toggleScanning}
            style={{
              marginTop: 6,
              width: "100%",
              padding: "4px 8px",
              background: "rgba(0,255,136,0.15)",
              border: "1px solid #00ff88",
              color: "#00ff88",
              fontFamily: "'Orbitron', sans-serif",
              fontSize: 9,
              cursor: "pointer",
              borderRadius: 2,
            }}
          >
            ⚡ START AI SCAN
          </button>
        </div>
      )}

      {/* Tabs */}
      <div style={{ display: "flex", gap: 0, borderBottom: "1px solid rgba(0,212,255,0.08)" }}>
        {tabs.map((t) => (
          <button
            key={t.id}
            onClick={() => setTab(t.id)}
            style={{
              flex: 1,
              padding: "4px 0",
              fontSize: 8,
              letterSpacing: 1,
              border: "none",
              borderBottom: tab === t.id ? "1px solid var(--jarvis-cyan)" : "1px solid transparent",
              background: tab === t.id ? "rgba(0,212,255,0.05)" : "transparent",
              color: tab === t.id ? "var(--jarvis-cyan)" : "var(--jarvis-text-dim)",
              cursor: "pointer",
              fontFamily: "'Orbitron', sans-serif",
            }}
          >
            {t.label}
          </button>
        ))}
      </div>

      {/* Content */}
      <div style={{ flex: 1, overflowY: "auto", padding: "6px 8px" }}>
        {tab === "situation" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
            {insights.map((ins) => (
              <div
                key={ins.label}
                style={{
                  display: "flex",
                  justifyContent: "space-between",
                  padding: "4px 8px",
                  background: "rgba(0,10,20,0.4)",
                  border: "1px solid rgba(0,212,255,0.06)",
                }}
              >
                <span style={{ fontSize: 9, color: "var(--jarvis-text-dim)" }}>{ins.label}</span>
                <span style={{ fontSize: 10, color: ins.color, fontFamily: "'Share Tech Mono', monospace" }}>
                  {ins.value}
                </span>
              </div>
            ))}
          </div>
        )}

        {tab === "evidence" && (
          <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
            {!isScanning ? (
              <div style={{ fontSize: 10, color: "var(--jarvis-text-dim)", padding: 6 }}>
                Evidence scan is paused. Click START SCAN to run evidence evaluation.
              </div>
            ) : (
              evidenceItems.map((ev) => (
                <div
                  key={ev.name}
                  style={{
                    padding: "6px 8px",
                    background: "rgba(0,10,20,0.4)",
                    border: "1px solid rgba(0,212,255,0.06)",
                  }}
                >
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 4 }}>
                    <span style={{ fontSize: 10, color: "var(--jarvis-text)" }}>{ev.name}</span>
                    <span
                      style={{
                        fontSize: 9,
                        color: ev.direction === "bullish" ? "var(--jarvis-green)" : "var(--jarvis-red)",
                      }}
                    >
                      {ev.direction}
                    </span>
                  </div>
                  <div style={{ display: "flex", gap: 8 }}>
                    <Bar label="STR" value={ev.strength} color="var(--jarvis-cyan)" />
                    <Bar label="CON" value={ev.confidence} color="var(--jarvis-green)" />
                  </div>
                </div>
              ))
            )}
          </div>
        )}

        {tab === "decisions" && (
          <div style={{ padding: 4, color: "var(--jarvis-text-dim)", fontSize: 11 }}>
            {!isScanning ? (
              "Decision Scanner is OFF. Enable START SCAN to evaluate trade opportunities."
            ) : (
              <>
                Trade Candidate: {symbol} Bullish
                <br />
                Entry: Market Price
                <br />
                Status: Awaiting Risk Approval
              </>
            )}
          </div>
        )}

        {tab === "ai" && (
          <div style={{ padding: 4 }}>
            <button
              style={{
                display: "block",
                width: "100%",
                padding: "6px 8px",
                marginBottom: 4,
                background: "rgba(0,212,255,0.05)",
                border: "1px solid rgba(0,212,255,0.1)",
                color: "var(--jarvis-text)",
                fontSize: 10,
                cursor: "pointer",
                textAlign: "left",
              }}
            >
              💡 Explain this Market Structure
            </button>
            <button
              style={{
                display: "block",
                width: "100%",
                padding: "6px 8px",
                marginBottom: 4,
                background: "rgba(0,212,255,0.05)",
                border: "1px solid rgba(0,212,255,0.1)",
                color: "var(--jarvis-text)",
                fontSize: 10,
                cursor: "pointer",
                textAlign: "left",
              }}
            >
              💡 Why is this OB valid?
            </button>
            <button
              style={{
                display: "block",
                width: "100%",
                padding: "6px 8px",
                marginBottom: 4,
                background: "rgba(0,212,255,0.05)",
                border: "1px solid rgba(0,212,255,0.1)",
                color: "var(--jarvis-text)",
                fontSize: 10,
                cursor: "pointer",
                textAlign: "left",
              }}
            >
              💡 Compare to yesterday
            </button>
          </div>
        )}
      </div>
    </div>
  );
}

function Bar({ label, value, color }: { label: string; value: number; color: string }) {
  return (
    <div style={{ flex: 1 }}>
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          fontSize: 7,
          color: "var(--jarvis-text-dim)",
          marginBottom: 1,
        }}
      >
        <span>{label}</span>
        <span>{value}%</span>
      </div>
      <div style={{ height: 3, background: "rgba(0,10,20,0.5)", borderRadius: 1 }}>
        <div style={{ width: `${value}%`, height: "100%", background: color, borderRadius: 1 }} />
      </div>
    </div>
  );
}
