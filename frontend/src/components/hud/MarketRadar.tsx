/* Market Radar — Live TradingView Real-time Instrument Monitoring Panel. */

import { useState, useEffect } from "react";
import { motion } from "framer-motion";
import { useHermesStore } from "../../store/hermesStore";
import { authFetch } from "../../lib/http";

interface SymbolData {
  name: string;
  trend: "bullish" | "bearish" | "neutral" | "watch";
  evidence: number;
  scenario: string;
  volatility: string;
  risk: string;
  status: string;
  livePrice?: number;
  liveChange?: number;
  source?: string;
}

const SYMBOLS: SymbolData[] = [
  { name: "XAUUSD", trend: "bullish", evidence: 87, scenario: "Breakout Pullback", volatility: "High", risk: "Medium", status: "active" },
  { name: "EURUSD", trend: "bearish", evidence: 72, scenario: "Distribution Top", volatility: "Normal", risk: "Low", status: "watching" },
  { name: "GBPUSD", trend: "neutral", evidence: 54, scenario: "Range Bound", volatility: "Low", risk: "Low", status: "idle" },
  { name: "USDJPY", trend: "bullish", evidence: 81, scenario: "Momentum Continuation", volatility: "Medium", risk: "Medium", status: "active" },
  { name: "BTCUSD", trend: "watch", evidence: 68, scenario: "Consolidation", volatility: "Very High", risk: "High", status: "watching" },
  { name: "US30", trend: "bullish", evidence: 76, scenario: "Trend Follow", volatility: "Medium", risk: "Medium", status: "active" },
  { name: "AUDUSD", trend: "bearish", evidence: 63, scenario: "Distribution", volatility: "Normal", risk: "Low", status: "idle" },
  { name: "USDCAD", trend: "neutral", evidence: 45, scenario: "None", volatility: "Low", risk: "Low", status: "idle" },
];

const TREND_COLOR: Record<string, string> = {
  bullish: "var(--jarvis-green)",
  bearish: "var(--jarvis-red)",
  neutral: "var(--jarvis-text-dim)",
  watch: "var(--jarvis-yellow)",
};

const STATUS_COLOR: Record<string, string> = {
  active: "var(--jarvis-green)",
  watching: "var(--jarvis-yellow)",
  idle: "var(--jarvis-text-dim)",
};

export default function MarketRadar() {
  const [sort, setSort] = useState<"evidence" | "name">("evidence");
  const [search, setSearch] = useState("");
  const [livePrices, setLivePrices] = useState<Record<string, { price: number; change: number; source: string }>>({});
  const selectedSymbol = useHermesStore((s) => s.selectedSymbol);
  const setSelectedSymbol = useHermesStore((s) => s.setSelectedSymbol);

  // Poll live TradingView quotes for all symbols
  useEffect(() => {
    let isMounted = true;
    const fetchQuotes = async () => {
      const results: Record<string, { price: number; change: number; source: string }> = {};
      for (const sym of SYMBOLS) {
        try {
          const res = await authFetch(`/api/v1/market-realtime/quote/${sym.name}`);
          if (res.ok) {
            const data = await res.json();
            if (data && data.last) {
              results[sym.name] = {
                price: data.last,
                change: data.percent_change_24h || 0.0,
                source: data.source || "tradingview",
              };
            }
          }
        } catch (e) {
          // ignore error
        }
      }
      if (isMounted) {
        setLivePrices(results);
      }
    };

    fetchQuotes();
    const interval = setInterval(fetchQuotes, 4000);
    return () => {
      isMounted = false;
      clearInterval(interval);
    };
  }, []);

  const filtered = SYMBOLS.map((s) => ({
    ...s,
    livePrice: livePrices[s.name]?.price,
    liveChange: livePrices[s.name]?.change,
    source: livePrices[s.name]?.source,
  }))
    .filter((s) => s.name.toLowerCase().includes(search.toLowerCase()))
    .sort((a, b) => (sort === "evidence" ? b.evidence - a.evidence : a.name.localeCompare(b.name)));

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
          display: "flex",
          alignItems: "center",
          gap: 8,
        }}
      >
        <span
          style={{
            fontSize: 9,
            color: "var(--jarvis-cyan)",
            letterSpacing: 2,
            fontFamily: "'Orbitron', sans-serif",
            fontWeight: 700,
          }}
        >
          MARKET RADAR (LIVE TRADINGVIEW FEED)
        </span>
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="🔍 Search"
          style={{
            marginLeft: "auto",
            width: 90,
            padding: "2px 6px",
            background: "rgba(0,10,20,0.5)",
            border: "1px solid rgba(0,212,255,0.15)",
            color: "var(--jarvis-text)",
            fontSize: 10,
            fontFamily: "'Share Tech Mono', monospace",
            outline: "none",
          }}
        />
      </div>

      {/* Header row */}
      <div
        style={{
          display: "grid",
          gridTemplateColumns: "70px 90px 1fr 50px 50px",
          padding: "4px 12px",
          fontSize: 8,
          color: "var(--jarvis-text-dim)",
          letterSpacing: 1,
          borderBottom: "1px solid rgba(0,212,255,0.06)",
        }}
      >
        <span onClick={() => setSort("name")} style={{ cursor: "pointer" }}>
          SYMBOL
        </span>
        <span>LIVE TRADINGVIEW</span>
        <span>SCENARIO</span>
        <span onClick={() => setSort("evidence")} style={{ cursor: "pointer" }}>
          EVID
        </span>
        <span>STATUS</span>
      </div>

      {/* Rows */}
      <div style={{ flex: 1, overflowY: "auto" }}>
        {filtered.map((sym) => (
          <motion.div
            key={sym.name}
            onClick={() => setSelectedSymbol(sym.name)}
            whileHover={{ backgroundColor: "rgba(0,212,255,0.05)" }}
            style={{
              display: "grid",
              gridTemplateColumns: "70px 90px 1fr 50px 50px",
              padding: "6px 12px",
              cursor: "pointer",
              background: selectedSymbol === sym.name ? "rgba(0,212,255,0.08)" : "transparent",
              borderLeft: selectedSymbol === sym.name ? "2px solid var(--jarvis-cyan)" : "2px solid transparent",
              alignItems: "center",
            }}
          >
            {/* Symbol */}
            <div style={{ display: "flex", alignItems: "center", gap: 4 }}>
              <div
                style={{
                  width: 6,
                  height: 6,
                  borderRadius: "50%",
                  background: TREND_COLOR[sym.trend],
                  flexShrink: 0,
                }}
              />
              <span
                style={{
                  fontSize: 11,
                  color: "var(--jarvis-text)",
                  fontFamily: "'Share Tech Mono', monospace",
                  fontWeight: "bold",
                }}
              >
                {sym.name}
              </span>
            </div>

            {/* Live Price from TradingView */}
            <div style={{ display: "flex", flexDirection: "column" }}>
              <span
                style={{
                  fontSize: 11,
                  color: "var(--jarvis-green)",
                  fontFamily: "'Share Tech Mono', monospace",
                  fontWeight: "bold",
                }}
              >
                {sym.livePrice ? sym.livePrice.toLocaleString() : "..."}
              </span>
              <span style={{ fontSize: 7, color: "var(--jarvis-cyan)", opacity: 0.8 }}>
                TV · LIVE
              </span>
            </div>

            {/* Scenario */}
            <span
              style={{
                fontSize: 10,
                color: "var(--jarvis-text-dim)",
                overflow: "hidden",
                textOverflow: "ellipsis",
                whiteSpace: "nowrap",
              }}
            >
              {sym.scenario}
            </span>

            {/* Evidence Score */}
            <span
              style={{
                fontSize: 11,
                color:
                  sym.evidence > 70
                    ? "var(--jarvis-cyan)"
                    : sym.evidence > 50
                    ? "var(--jarvis-text-dim)"
                    : "var(--jarvis-red)",
                fontFamily: "'Share Tech Mono', monospace",
              }}
            >
              {sym.evidence}%
            </span>

            {/* Status */}
            <span
              style={{
                fontSize: 9,
                color: STATUS_COLOR[sym.status],
                letterSpacing: 1,
              }}
            >
              {sym.status.toUpperCase()}
            </span>
          </motion.div>
        ))}
      </div>
    </div>
  );
}
