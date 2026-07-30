/* Architecture Pipeline — Real-time interactive processing pipeline visualization. */

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { motion } from "framer-motion";
import { useHermesStore } from "../../store/hermesStore";
import PipelineStageDetailModal from "./PipelineStageDetailModal";

const STATUS_STYLE: Record<string, { bg: string; border: string; text: string }> = {
  healthy: { bg: "rgba(0,255,136,0.08)", border: "rgba(0,255,136,0.4)", text: "var(--jarvis-green)" },
  processing: { bg: "rgba(255,204,0,0.1)", border: "rgba(255,204,0,0.5)", text: "var(--jarvis-yellow)" },
  issue: { bg: "rgba(255,0,68,0.1)", border: "rgba(255,0,68,0.5)", text: "var(--jarvis-red)" },
  idle: { bg: "rgba(100,100,100,0.04)", border: "rgba(100,100,100,0.2)", text: "var(--jarvis-text-dim)" },
};

const BASE_STAGES = [
  { id: "market", label: "MARKET DATA", baseLat: 4 },
  { id: "structure", label: "STRUCTURE", baseLat: 10 },
  { id: "smart", label: "SMART MONEY", baseLat: 8 },
  { id: "evidence", label: "EVIDENCE", baseLat: 6 },
  { id: "scenarios", label: "SCENARIOS", baseLat: 9 },
  { id: "decisions", label: "DECISIONS", baseLat: 14 },
  { id: "strategy", label: "STRATEGY", baseLat: 18 },
  { id: "portfolio", label: "PORTFOLIO", baseLat: 6 },
  { id: "risk", label: "RISK", baseLat: 11 },
  { id: "twin", label: "DIGITAL TWIN", baseLat: 15 },
  { id: "execution", label: "EXECUTION", baseLat: 12 },
  { id: "broker", label: "BROKER", baseLat: 10 },
];

export default function ArchitecturePipeline() {
  const isScanning = useHermesStore((s) => s.isScanning);
  const [activeStep, setActiveStep] = useState(0);
  const [latencies, setLatencies] = useState<Record<string, number>>({});
  const [selectedStageId, setSelectedStageId] = useState<string | null>(null);

  // Cycle processing pulse when scanning is active
  useEffect(() => {
    if (!isScanning) {
      setActiveStep(0);
      return;
    }

    const interval = setInterval(() => {
      setActiveStep((prev) => (prev + 1) % BASE_STAGES.length);
      setLatencies(() => {
        const next: Record<string, number> = {};
        BASE_STAGES.forEach((st) => {
          next[st.id] = Math.max(2, Math.round(st.baseLat + (Math.random() * 6 - 3)));
        });
        return next;
      });
    }, 800);

    return () => clearInterval(interval);
  }, [isScanning]);

  return (
    <>
      <div
        style={{
          background: "rgba(0,15,30,0.6)",
          border: "1px solid rgba(0,212,255,0.15)",
          padding: "8px 12px",
        }}
      >
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            fontSize: 9,
            color: "var(--jarvis-text-dim)",
            letterSpacing: 2,
            fontFamily: "'Orbitron', sans-serif",
            marginBottom: 8,
          }}
        >
          <span>PROCESSING PIPELINE (CLICK ANY STAGE FOR LIVE DETAILS)</span>
          <span
            style={{
              color: isScanning ? "var(--jarvis-green)" : "var(--jarvis-cyan)",
              fontSize: 9,
              letterSpacing: 1,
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
            {isScanning ? "PIPELINE ACTIVE (12 ENGINES RUNNING)" : "MARKET FEED ACTIVE — ENGINES IDLE"}
          </span>
        </div>

        <div
          style={{
            display: "grid",
            gridTemplateColumns: `repeat(${BASE_STAGES.length}, 1fr)`,
            gap: 3,
            alignItems: "center",
          }}
        >
          {BASE_STAGES.map((stage, i) => {
            let health: "healthy" | "processing" | "idle" = "idle";
            if (!isScanning) {
              health = i === 0 ? "healthy" : "idle";
            } else {
              health = i === activeStep ? "processing" : "healthy";
            }

            const style = STATUS_STYLE[health];
            const lat = latencies[stage.id] || stage.baseLat;

            return (
              <div key={stage.id} style={{ display: "flex", alignItems: "center" }}>
                <motion.div
                  whileHover={{ scale: 1.12, y: -2 }}
                  onClick={() => setSelectedStageId(stage.id)}
                  title={`Click to view live details for ${stage.label}`}
                  style={{
                    flex: 1,
                    minWidth: 0,
                    padding: "6px 4px",
                    background: style.bg,
                    border: `1px solid ${style.border}`,
                    textAlign: "center",
                    cursor: "pointer",
                    position: "relative",
                    transition: "all 0.2s ease-out",
                  }}
                >
                  <div
                    style={{
                      fontSize: 7,
                      color: style.text,
                      letterSpacing: 0.5,
                      fontFamily: "'Orbitron', sans-serif",
                      whiteSpace: "nowrap",
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      fontWeight: health === "processing" ? "bold" : "normal",
                    }}
                  >
                    {stage.label}
                  </div>
                  <div
                    style={{
                      fontSize: 7,
                      color: "var(--jarvis-text-dim)",
                      marginTop: 1,
                      fontFamily: "'Share Tech Mono', monospace",
                    }}
                  >
                    {health !== "idle" ? `${lat}ms` : "—"}
                  </div>
                  {health === "processing" && (
                    <motion.div
                      animate={{ opacity: [0.3, 1, 0.3], scale: [1, 1.4, 1] }}
                      transition={{ duration: 0.6, repeat: Infinity }}
                      style={{
                        position: "absolute",
                        top: 2,
                        right: 2,
                        width: 5,
                        height: 5,
                        borderRadius: "50%",
                        background: style.text,
                        boxShadow: `0 0 6px ${style.text}`,
                      }}
                    />
                  )}
                </motion.div>
                {i < BASE_STAGES.length - 1 && (
                  <div
                    style={{
                      width: 6,
                      height: 1,
                      background: isScanning && i <= activeStep ? "var(--jarvis-green)" : style.text,
                      opacity: isScanning && i <= activeStep ? 0.8 : 0.2,
                      margin: "0 1px",
                    }}
                  />
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Stage Detail Portal Modal */}
      {selectedStageId &&
        createPortal(
          <PipelineStageDetailModal
            stageId={selectedStageId}
            onClose={() => setSelectedStageId(null)}
            onSelectStage={(id) => setSelectedStageId(id)}
          />,
          document.body
        )}
    </>
  );
}
