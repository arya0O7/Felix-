/* Kronos Foundation Model Header Badge — Top Header Indicator & Interactive Full Studio Trigger. */

import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { authFetch } from "../../lib/http";
import { useHermesStore } from "../../store/hermesStore";
import KronosStudioModal from "./KronosStudioModal";

interface KronosData {
  symbol: string;
  timeframe: string;
  model_version: string;
  forecast_horizon: number;
  confidence_score: number;
  expected_direction: string;
  expected_change_pct: number;
  volatility_forecast: number;
  predicted_candles: Array<{ step: number; close: number; high: number; low: number }>;
  upper_band: number[];
  lower_band: number[];
}

export default function KronosHeaderBadge() {
  const selectedSymbol = useHermesStore((s) => s.selectedSymbol) || "XAUUSD";
  const [data, setData] = useState<KronosData | null>(null);
  const [showStudio, setShowStudio] = useState(false);

  useEffect(() => {
    let mounted = true;
    const fetchKronos = async () => {
      try {
        const res = await authFetch(
          `/api/v1/scenarios/kronos/forecast/${selectedSymbol}?timeframe=M15&horizon=12`
        );
        if (res.ok) {
          const json = await res.json();
          if (mounted) setData(json);
        }
      } catch (err) {
        console.warn("Kronos forecast fetch warning:", err);
      }
    };

    fetchKronos();
    const interval = setInterval(fetchKronos, 15000);
    return () => {
      mounted = false;
      clearInterval(interval);
    };
  }, [selectedSymbol]);

  const directionColor =
    data?.expected_direction === "Bullish"
      ? "var(--jarvis-green)"
      : data?.expected_direction === "Bearish"
      ? "var(--jarvis-red)"
      : "var(--jarvis-cyan)";

  return (
    <>
      <div style={{ position: "relative" }}>
        {/* Top Header Badge */}
        <motion.div
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          onClick={() => setShowStudio(true)}
          style={{
            display: "flex",
            alignItems: "center",
            gap: 6,
            padding: "3px 10px",
            borderRadius: 3,
            background: "rgba(120, 0, 255, 0.12)",
            border: "1px solid rgba(180, 80, 255, 0.4)",
            boxShadow: "0 0 10px rgba(160, 50, 255, 0.2)",
            cursor: "pointer",
            userSelect: "none",
          }}
        >
          <span
            style={{
              width: 6,
              height: 6,
              borderRadius: "50%",
              background: "#b855ff",
              boxShadow: "0 0 8px #b855ff",
              animation: "pulse-glow 1.5s infinite",
            }}
          />
          <span
            style={{
              fontSize: 9,
              fontWeight: 800,
              color: "#e2b8ff",
              fontFamily: "'Orbitron', sans-serif",
              letterSpacing: 1,
            }}
          >
            KRONOS FM [{selectedSymbol}]
          </span>

          {data && (
            <span
              style={{
                fontSize: 9,
                fontFamily: "'Share Tech Mono', monospace",
                color: directionColor,
                display: "flex",
                alignItems: "center",
                gap: 4,
              }}
            >
              <span>{data.expected_direction === "Bullish" ? "▲" : "▼"}</span>
              <span>
                {data.expected_change_pct > 0
                  ? `+${data.expected_change_pct}%`
                  : `${data.expected_change_pct}%`}
              </span>
              <span style={{ color: "var(--jarvis-text-dim)", fontSize: 8 }}>
                ({Math.round(data.confidence_score * 100)}%)
              </span>
            </span>
          )}
        </motion.div>
      </div>

      {/* Full Window Kronos Studio Modal */}
      <KronosStudioModal isOpen={showStudio} onClose={() => setShowStudio(false)} />
    </>
  );
}
