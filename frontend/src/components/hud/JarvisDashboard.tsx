/* JarvisDashboard v2.0 — mission control layout with all panels. */

import { useEffect } from "react";
import AISituationCenter from "./AISituationCenter";
import MarketRadar from "./MarketRadar";
import ArchitecturePipeline from "./ArchitecturePipeline";
import EventTimeline from "./EventTimeline";
import { useHermesStore } from "../../store/hermesStore";

export default function JarvisDashboard() {
  const updatePipeline = useHermesStore((s) => s.updatePipeline);
  const pipeline = useHermesStore((s) => s.pipeline);

  // Animate pipeline
  useEffect(() => {
    const t = setInterval(() => {
      updatePipeline(pipeline.map((s) => ({
        ...s,
        latency: Math.max(2, s.latency + (Math.random() - 0.5) * 8),
        queue: Math.max(0, Math.min(30, s.queue + Math.floor((Math.random() - 0.5) * 3))),
      })));
    }, 3000);
    return () => clearInterval(t);
  }, []);

  return (
    <div style={{ display: "grid", gridTemplateColumns: "minmax(500px, 1.2fr) minmax(360px, 1fr)", gridTemplateRows: "auto 1fr auto", height: "100%", gap: 0 }}>
      {/* Top row: Situation Center */}
      <div style={{ gridColumn: "1 / -1", padding: "12px 16px 8px" }}>
        <AISituationCenter />
      </div>

      {/* Middle left: Market Radar */}
      <div style={{ padding: "0 0 0 16px", overflow: "hidden" }}>
        <MarketRadar />
      </div>

      {/* Middle right: Event Timeline */}
      <div style={{ padding: "0 16px 0 8px", overflow: "hidden" }}>
        <EventTimeline />
      </div>

      {/* Bottom: Architecture Pipeline */}
      <div style={{ gridColumn: "1 / -1", padding: "8px 16px 12px" }}>
        <ArchitecturePipeline />
      </div>
    </div>
  );
}
