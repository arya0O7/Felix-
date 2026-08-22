/* Chart Toolbar — SCAN CONTROLS, chart mode, chart type, timeframe, overlay toggles. */

import { useHermesStore } from "../../store/hermesStore";

type ChartType = "candle" | "line" | "area" | "heikin_ashi";

interface Props {
  mode: "canvas" | "tv";
  onModeChange: (m: "canvas" | "tv") => void;
  chartType: ChartType;
  onChartTypeChange: (t: ChartType) => void;
  timeframe: string;
  onTimeframeChange: (t: string) => void;
  overlays: Record<string, boolean>;
  onToggleOverlay: (key: string) => void;
  symbol: string;
}

const CHART_TYPES: { id: ChartType; label: string }[] = [
  { id: "candle", label: "Candlestick" },
  { id: "line", label: "Line" },
  { id: "area", label: "Area" },
  { id: "heikin_ashi", label: "Heikin Ashi" },
];

const TIMEFRAMES = ["M1", "M5", "M15", "M30", "H1", "H4", "D1", "W1"];

const OVERLAY_CONFIG: { key: string; label: string; color: string }[] = [
  { key: "structure", label: "Structure", color: "#C39BD3" },
  { key: "smartMoney", label: "Smart Money", color: "var(--jarvis-cyan)" },
  { key: "evidence", label: "Evidence", color: "var(--jarvis-orange)" },
  { key: "scenarios", label: "Scenarios", color: "var(--jarvis-yellow)" },
  { key: "decisions", label: "Decisions", color: "var(--jarvis-green)" },
  { key: "positions", label: "Positions", color: "#00ff88" },
];

export default function ChartToolbar({
  mode,
  onModeChange,
  chartType,
  onChartTypeChange,
  timeframe,
  onTimeframeChange,
  overlays,
  onToggleOverlay,
  symbol,
}: Props) {
  const isScanning = useHermesStore((s) => s.isScanning);
  const toggleScanning = useHermesStore((s) => s.toggleScanning);

  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        gap: 10,
        padding: "0 12px",
        background: "rgba(0,15,30,0.85)",
        borderBottom: "1px solid rgba(0,212,255,0.15)",
        height: 40,
        fontSize: 11,
        overflowX: "auto",
      }}
    >
      {/* SCAN CONTROLLER BUTTON */}
      <button
        onClick={toggleScanning}
        style={{
          display: "flex",
          alignItems: "center",
          gap: 6,
          padding: "4px 12px",
          borderRadius: 3,
          fontFamily: "'Orbitron', sans-serif",
          fontSize: 10,
          fontWeight: 700,
          letterSpacing: 1,
          cursor: "pointer",
          border: isScanning
            ? "1px solid #00ff88"
            : "1px solid rgba(0,212,255,0.4)",
          background: isScanning
            ? "rgba(0,255,136,0.15)"
            : "rgba(0,212,255,0.1)",
          color: isScanning ? "#00ff88" : "var(--jarvis-cyan)",
          boxShadow: isScanning
            ? "0 0 10px rgba(0,255,136,0.4)"
            : "0 0 6px rgba(0,212,255,0.2)",
          transition: "all 0.2s ease-out",
        }}
      >
        <span
          style={{
            width: 7,
            height: 7,
            borderRadius: "50%",
            background: isScanning ? "#00ff88" : "var(--jarvis-cyan)",
            boxShadow: isScanning ? "0 0 6px #00ff88" : "none",
          }}
        />
        {isScanning ? "SCAN ACTIVE" : "START SCAN"}
      </button>

      {/* Mode Status Tag */}
      <span
        style={{
          fontSize: 9,
          fontFamily: "'Share Tech Mono', monospace",
          padding: "2px 6px",
          borderRadius: 2,
          background: isScanning ? "rgba(0,255,136,0.1)" : "rgba(255,255,255,0.05)",
          color: isScanning ? "#00ff88" : "var(--jarvis-text-dim)",
          letterSpacing: 1,
        }}
      >
        {isScanning ? "AI SCANNING ON" : "LIVE DATA ONLY"}
      </span>

      <div style={{ width: 1, height: 20, background: "rgba(0,212,255,0.15)" }} />

      {/* Symbol */}
      <span
        style={{
          fontFamily: "'Orbitron', sans-serif",
          color: "var(--jarvis-cyan)",
          fontSize: 13,
          letterSpacing: 2,
          fontWeight: 700,
        }}
      >
        {symbol}
      </span>

      <div style={{ width: 1, height: 20, background: "rgba(0,212,255,0.15)" }} />

      {/* Mode Switcher */}
      <div style={{ display: "flex", background: "rgba(0,10,20,0.6)", borderRadius: 3, padding: 2, border: "1px solid rgba(0,212,255,0.15)" }}>
        <button
          onClick={() => onModeChange("canvas")}
          style={{
            padding: "2px 8px",
            fontSize: 10,
            fontFamily: "'Share Tech Mono', monospace",
            background: mode === "canvas" ? "var(--jarvis-cyan)" : "transparent",
            color: mode === "canvas" ? "#0a0a1a" : "var(--jarvis-text-dim)",
            border: "none",
            borderRadius: 2,
            cursor: "pointer",
            fontWeight: mode === "canvas" ? "bold" : "normal",
          }}
        >
          HUD Canvas
        </button>
        <button
          onClick={() => onModeChange("tv")}
          style={{
            padding: "2px 8px",
            fontSize: 10,
            fontFamily: "'Share Tech Mono', monospace",
            background: mode === "tv" ? "var(--jarvis-cyan)" : "transparent",
            color: mode === "tv" ? "#0a0a1a" : "var(--jarvis-text-dim)",
            border: "none",
            borderRadius: 2,
            cursor: "pointer",
            fontWeight: mode === "tv" ? "bold" : "normal",
          }}
        >
          TradingView Widget
        </button>
      </div>

      <div style={{ width: 1, height: 20, background: "rgba(0,212,255,0.15)" }} />

      {/* Chart type (only active in canvas mode) */}
      {CHART_TYPES.map((ct) => (
        <button
          key={ct.id}
          onClick={() => onChartTypeChange(ct.id)}
          disabled={mode === "tv"}
          style={{
            padding: "3px 8px",
            fontSize: 10,
            border: chartType === ct.id && mode === "canvas" ? "1px solid var(--jarvis-cyan)" : "1px solid transparent",
            background: chartType === ct.id && mode === "canvas" ? "rgba(0,212,255,0.1)" : "transparent",
            color: mode === "tv" ? "rgba(255,255,255,0.2)" : chartType === ct.id ? "var(--jarvis-cyan)" : "var(--jarvis-text-dim)",
            cursor: mode === "tv" ? "not-allowed" : "pointer",
          }}
        >
          {ct.label}
        </button>
      ))}

      <div style={{ width: 1, height: 20, background: "rgba(0,212,255,0.15)" }} />

      {/* Timeframes */}
      {TIMEFRAMES.map((tf) => (
        <button
          key={tf}
          onClick={() => onTimeframeChange(tf)}
          style={{
            padding: "3px 6px",
            fontSize: 10,
            fontFamily: "'Share Tech Mono', monospace",
            border: timeframe === tf ? "1px solid var(--jarvis-cyan)" : "1px solid transparent",
            background: timeframe === tf ? "rgba(0,212,255,0.1)" : "transparent",
            color: timeframe === tf ? "var(--jarvis-cyan)" : "var(--jarvis-text-dim)",
            cursor: "pointer",
            letterSpacing: 1,
          }}
        >
          {tf}
        </button>
      ))}

      <div style={{ width: 1, height: 20, background: "rgba(0,212,255,0.15)" }} />

      {/* Overlay toggles (Only enabled when SCAN ACTIVE) */}
      {OVERLAY_CONFIG.map((ov) => (
        <button
          key={ov.key}
          onClick={() => onToggleOverlay(ov.key)}
          disabled={mode === "tv" || !isScanning}
          style={{
            padding: "3px 8px",
            fontSize: 9,
            letterSpacing: 0.5,
            border: `1px solid ${overlays[ov.key] && mode === "canvas" && isScanning ? ov.color : "rgba(0,212,255,0.1)"}`,
            background: overlays[ov.key] && mode === "canvas" && isScanning ? `${ov.color}20` : "transparent",
            color: !isScanning || mode === "tv" ? "rgba(255,255,255,0.2)" : overlays[ov.key] ? ov.color : "var(--jarvis-text-dim)",
            cursor: !isScanning || mode === "tv" ? "not-allowed" : "pointer",
            transition: "all 0.2s",
          }}
        >
          {overlays[ov.key] && isScanning ? "◉" : "○"} {ov.label}
        </button>
      ))}
    </div>
  );
}
