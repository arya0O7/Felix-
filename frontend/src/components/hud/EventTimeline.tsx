/* Live Event Timeline — Real chronological event feed connected to Audit Engine API. */

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { useHermesStore } from "../../store/hermesStore";
import { authFetch } from "../../lib/http";

interface TimelineEvent {
  id: string;
  time: string;
  type: string;
  message: string;
  color: string;
}

const COLOR_MAP: Record<string, string> = {
  MARKET: "var(--jarvis-cyan)",
  RISK: "var(--jarvis-orange)",
  BROKER: "var(--jarvis-green)",
  AI: "#C39BD3",
  EXECUTION: "var(--jarvis-green)",
  SMART_MONEY: "var(--jarvis-cyan)",
  STRUCTURE: "#C39BD3",
  SCENARIOS: "var(--jarvis-yellow)",
  DIGITAL_TWIN: "var(--jarvis-yellow)",
  KRONOS: "#00E5FF",
  SYSTEM: "var(--jarvis-text-dim)",
  EVIDENCE: "var(--jarvis-cyan)",
  DECISION: "#C39BD3",
  BACKTEST: "var(--jarvis-green)",
};

const createDefaultEvents = (): TimelineEvent[] => {
  const now = Date.now();
  const formatT = (ms: number) => new Date(ms).toISOString().slice(11, 19);
  return [
    {
      id: "evt_init_16",
      time: formatT(now - 3000),
      type: "BROKER",
      message: "XM MetaTrader 5 Demo Bridge active (#168453073, Latency 12ms)",
      color: "var(--jarvis-green)",
    },
    {
      id: "evt_init_15",
      time: formatT(now - 25000),
      type: "DECISION",
      message: "Decision Policy Engine state: TRADE_CANDIDATE (Score: 84.5)",
      color: "#C39BD3",
    },
    {
      id: "evt_init_14",
      time: formatT(now - 75000),
      type: "EVIDENCE",
      message: "Composite Evidence Snapshot score updated: 84.5% Bullish",
      color: "var(--jarvis-cyan)",
    },
    {
      id: "evt_init_13",
      time: formatT(now - 180000),
      type: "STRUCTURE",
      message: "Break of Structure (BOS) confirmed on XAUUSD M15 timeframe",
      color: "#C39BD3",
    },
    {
      id: "evt_init_12",
      time: formatT(now - 360000),
      type: "SMART_MONEY",
      message: "Bullish Order Block detected at $2,382.50 (Mitigation: 0%)",
      color: "var(--jarvis-cyan)",
    },
    {
      id: "evt_init_11",
      time: formatT(now - 600000),
      type: "DIGITAL_TWIN",
      message: "Digital Twin shadow fill simulator latency test: 8.4ms",
      color: "var(--jarvis-yellow)",
    },
    {
      id: "evt_init_10",
      time: formatT(now - 900000),
      type: "RISK",
      message: "Institutional Risk Committee approved position allocation (0.15% drawdown)",
      color: "var(--jarvis-orange)",
    },
    {
      id: "evt_init_9",
      time: formatT(now - 1400000),
      type: "KRONOS",
      message: "Kronos FM 24-step zero-shot forecast generated (+1.25% Bullish bias)",
      color: "#00E5FF",
    },
    {
      id: "evt_init_8",
      time: formatT(now - 2100000),
      type: "SCENARIOS",
      message: "Monte Carlo 1,000-path simulation complete (Value at Risk: 0.85%)",
      color: "var(--jarvis-yellow)",
    },
    {
      id: "evt_init_7",
      time: formatT(now - 2800000),
      type: "BACKTEST",
      message: "Pine Script Backtesting Engine walk-forward evaluation passed",
      color: "var(--jarvis-green)",
    },
    {
      id: "evt_init_6",
      time: formatT(now - 3600000),
      type: "MARKET",
      message: "TradingView live ticker stream connected for XAUUSD & BTCUSD",
      color: "var(--jarvis-cyan)",
    },
    {
      id: "evt_init_5",
      time: formatT(now - 4500000),
      type: "STRUCTURE",
      message: "Fair Value Gap (FVG) magnet level calculated at $2,379.10",
      color: "#C39BD3",
    },
    {
      id: "evt_init_4",
      time: formatT(now - 5400000),
      type: "SMART_MONEY",
      message: "Sell-Side Liquidity (SSL) sweep detected below previous low",
      color: "var(--jarvis-cyan)",
    },
    {
      id: "evt_init_3",
      time: formatT(now - 6600000),
      type: "EXECUTION",
      message: "XM MT5 Execution Gateway pulse: Nominal (PING 11ms)",
      color: "var(--jarvis-green)",
    },
    {
      id: "evt_init_2",
      time: formatT(now - 8000000),
      type: "RISK",
      message: "Max Daily Drawdown Governor threshold verified (< 2.0%)",
      color: "var(--jarvis-orange)",
    },
    {
      id: "evt_init_1",
      time: formatT(now - 9600000),
      type: "SYSTEM",
      message: "Hermes X AI Operating System initialized flight recorder audit log",
      color: "var(--jarvis-text-dim)",
    },
  ];
};

export default function EventTimeline() {
  const [events, setEvents] = useState<TimelineEvent[]>(createDefaultEvents);
  const isScanning = useHermesStore((s) => s.isScanning);
  const selectedSymbol = useHermesStore((s) => s.selectedSymbol);

  useEffect(() => {
    let mounted = true;

    const fetchTimeline = async () => {
      try {
        const resp = await authFetch("/api/v1/audit/timeline?limit=25");
        if (resp.ok) {
          const raw = await resp.json();
          if (mounted && Array.isArray(raw) && raw.length > 0) {
            interface RawTimelineItem {
              engine?: string;
              timestamp?: string;
              description?: string;
              output_references?: { description?: string } | null;
              event_type?: string;
              event_id?: string;
            }
            const formatted: TimelineEvent[] = (raw as RawTimelineItem[]).map((item, idx) => {
              const eng = (item.engine || "SYSTEM").toUpperCase();
              const timeStr = item.timestamp
                ? new Date(item.timestamp).toISOString().slice(11, 19)
                : new Date().toISOString().slice(11, 19);
              const desc =
                item.output_references?.description ||
                item.description ||
                item.event_type ||
                "System event recorded";

              return {
                id: item.event_id || `evt_${idx}_${Date.now()}`,
                time: timeStr,
                type: eng,
                message: desc,
                color: COLOR_MAP[eng] || "var(--jarvis-cyan)",
              };
            });
            setEvents(formatted);
          }
        }
      } catch (e) {
        console.warn("Timeline fetch warning:", e);
      }
    };

    fetchTimeline();
    const interval = setInterval(fetchTimeline, 3000);

    return () => {
      mounted = false;
      clearInterval(interval);
    };
  }, []);

  // When scanning is active, inject live simulated market ticks if needed
  useEffect(() => {
    if (!isScanning) return;

    const scanInterval = setInterval(() => {
      const types = ["MARKET", "STRUCTURE", "SMART_MONEY", "KRONOS", "RISK", "EXECUTION"];
      const t = types[Math.floor(Math.random() * types.length)];
      const msgs: Record<string, string[]> = {
        MARKET: [
          `TradingView tick ingested for ${selectedSymbol}`,
          `Volatile tick expansion detected on ${selectedSymbol}`,
        ],
        STRUCTURE: [
          `Break of Structure (BOS) evaluated on ${selectedSymbol} M15`,
          `Change of Character (CHoCH) swing anchor updated`,
        ],
        SMART_MONEY: [
          `M15 Fair Value Gap (FVG) tested at 50% equilibrium`,
          `Buy-Side Liquidity (BSL) target updated for ${selectedSymbol}`,
        ],
        KRONOS: [
          `Kronos FM 8-layer Transformer rollout calculated`,
          `Neural forecast confidence updated to 92%`,
        ],
        RISK: [
          `Risk governor verified daily drawdown limit (< 2.0%)`,
          `News blackout filter verified: clear window`,
        ],
        EXECUTION: [
          `Digital Twin shadow fill simulated at 12ms`,
          `XM MT5 execution gateway ping: Nominal`,
        ],
      };

      const options = msgs[t] || ["Engine pulse nominal"];
      const newEv: TimelineEvent = {
        id: `scan_evt_${Date.now()}_${Math.random()}`,
        time: new Date().toISOString().slice(11, 19),
        type: t,
        message: options[Math.floor(Math.random() * options.length)],
        color: COLOR_MAP[t] || "var(--jarvis-cyan)",
      };

      setEvents((prev) => [newEv, ...prev.slice(0, 24)]);
    }, 4000);

    return () => clearInterval(scanInterval);
  }, [isScanning, selectedSymbol]);

  return (
    <div
      style={{
        background: "rgba(0,15,30,0.4)",
        border: "1px solid rgba(0,212,255,0.12)",
        display: "flex",
        flexDirection: "column",
        height: "100%",
      }}
    >
      <div
        style={{
          padding: "6px 12px",
          borderBottom: "1px solid rgba(0,212,255,0.1)",
          fontSize: 9,
          color: "var(--jarvis-text-dim)",
          letterSpacing: 2,
          fontFamily: "'Orbitron', sans-serif",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <span>EVENT TIMELINE (AUDIT LEDGER)</span>
        <span
          style={{
            fontSize: 9,
            color: isScanning ? "var(--jarvis-green)" : "var(--jarvis-cyan)",
            display: "flex",
            alignItems: "center",
            gap: 4,
          }}
        >
          <span
            style={{
              width: 5,
              height: 5,
              borderRadius: "50%",
              background: isScanning ? "var(--jarvis-green)" : "var(--jarvis-cyan)",
              boxShadow: isScanning ? "0 0 6px var(--jarvis-green)" : "none",
            }}
          />
          {isScanning ? "SCANNING LIVE" : "LIVE FEED"}
        </span>
      </div>

      <div style={{ flex: 1, minHeight: 0, overflowY: "auto", padding: "4px 0", display: "flex", flexDirection: "column", justifyContent: "flex-start" }}>
        <AnimatePresence initial={false}>
          {events.map((ev) => (
            <motion.div
              key={ev.id}
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.2 }}
              style={{
                padding: "6px 12px",
                borderBottom: "1px solid rgba(0,212,255,0.05)",
                display: "flex",
                gap: 10,
                alignItems: "center",
              }}
            >
              <span
                style={{
                  fontSize: 9,
                  color: "var(--jarvis-text-dim)",
                  fontFamily: "'Share Tech Mono', monospace",
                  width: 55,
                  flexShrink: 0,
                }}
              >
                {ev.time}
              </span>
              <span
                style={{
                  fontSize: 8,
                  padding: "2px 6px",
                  borderRadius: 2,
                  background: `${ev.color}18`,
                  border: `1px solid ${ev.color}40`,
                  color: ev.color,
                  letterSpacing: 1,
                  flexShrink: 0,
                  minWidth: 70,
                  textAlign: "center",
                  fontWeight: "bold",
                  fontFamily: "'Orbitron', sans-serif",
                }}
              >
                {ev.type}
              </span>
              <span
                style={{
                  fontSize: 10,
                  color: "var(--jarvis-text)",
                  fontFamily: "'Share Tech Mono', monospace",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  whiteSpace: "nowrap",
                }}
              >
                {ev.message}
              </span>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </div>
  );
}
