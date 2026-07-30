/* Professional Chart Workspace — center of the trading experience. */

import { useState } from "react";
import ChartCanvas from "./ChartCanvas";
import ChartToolbar from "./ChartToolbar";
import Watchlist from "./Watchlist";
import AISidebar from "./AISidebar";
import ReplayControls from "./ReplayControls";
import { useHermesStore } from "../../store/hermesStore";

export default function ChartWorkspace() {
  const [mode, setMode] = useState<"canvas" | "tv">("canvas");
  const [chartType, setChartType] = useState<"candle" | "line" | "area" | "heikin_ashi">("candle");
  const [timeframe, setTimeframe] = useState("M15");
  const [overlays, setOverlays] = useState({
    structure: true,
    smartMoney: true,
    evidence: true,
    scenarios: true,
    decisions: true,
    positions: true,
  });

  const selectedSymbol = useHermesStore((s) => s.selectedSymbol);

  const toggleOverlay = (key: keyof typeof overlays) => {
    setOverlays((prev) => ({ ...prev, [key]: !prev[key] }));
  };

  return (
    <div style={{ display: "grid", gridTemplateColumns: "220px 1fr 280px", gridTemplateRows: "40px 1fr 44px", height: "100%", gap: 0 }}>
      {/* Toolbar */}
      <div style={{ gridColumn: "1 / -1" }}>
        <ChartToolbar
          mode={mode}
          onModeChange={setMode}
          chartType={chartType}
          onChartTypeChange={setChartType}
          timeframe={timeframe}
          onTimeframeChange={setTimeframe}
          overlays={overlays}
          onToggleOverlay={(key) => toggleOverlay(key as keyof typeof overlays)}
          symbol={selectedSymbol}
        />
      </div>

      {/* Left: Watchlist */}
      <div style={{ borderRight: "1px solid rgba(0,212,255,0.1)", overflow: "hidden" }}>
        <Watchlist />
      </div>

      {/* Center: Main Chart */}
      <div style={{ position: "relative", overflow: "hidden", minHeight: 0 }}>
        <ChartCanvas
          mode={mode}
          symbol={selectedSymbol}
          chartType={chartType}
          timeframe={timeframe}
          overlays={overlays}
        />
      </div>

      {/* Right: AI Sidebar */}
      <div style={{ borderLeft: "1px solid rgba(0,212,255,0.1)", overflow: "hidden" }}>
        <AISidebar symbol={selectedSymbol} />
      </div>

      {/* Bottom: Replay Controls */}
      <div style={{ gridColumn: "1 / -1", borderTop: "1px solid rgba(0,212,255,0.1)" }}>
        <ReplayControls />
      </div>
    </div>
  );
}
