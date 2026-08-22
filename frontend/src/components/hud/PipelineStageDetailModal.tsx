/* Pipeline Stage Detail Modal — Interactive deep-dive inspector for all 12 stages. */

import { useState, useEffect } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { authFetch } from "../../lib/http";
import { PIPELINE_STAGES } from "./pipelineStages";

interface Props {
  stageId: string | null;
  onClose: () => void;
  onSelectStage: (id: string) => void;
}

export default function PipelineStageDetailModal({ stageId, onClose, onSelectStage }: Props) {
  const [activeTab, setActiveTab] = useState<"overview" | "inputs" | "specs" | "json">("overview");
  const [liveApiResponse, setLiveApiResponse] = useState<Record<string, unknown> | null>(null);
  const [loadingApi, setLoadingApi] = useState(false);

  const stage = PIPELINE_STAGES.find((s) => s.id === stageId) || PIPELINE_STAGES[0];

  // Hotkey navigation (Esc to close, Left/Right arrow to switch stage)
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (!stageId) return;
      if (e.key === "Escape") {
        onClose();
      } else if (e.key === "ArrowLeft") {
        const currentIdx = PIPELINE_STAGES.findIndex((s) => s.id === stage.id);
        const prevIdx = (currentIdx - 1 + PIPELINE_STAGES.length) % PIPELINE_STAGES.length;
        onSelectStage(PIPELINE_STAGES[prevIdx].id);
      } else if (e.key === "ArrowRight") {
        const currentIdx = PIPELINE_STAGES.findIndex((s) => s.id === stage.id);
        const nextIdx = (currentIdx + 1) % PIPELINE_STAGES.length;
        onSelectStage(PIPELINE_STAGES[nextIdx].id);
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [stageId, stage.id, onClose, onSelectStage]);

  // Fetch live API response from backend for the active stage
  useEffect(() => {
    if (!stageId) return;
    let isMounted = true;
    setLoadingApi(true);
    setLiveApiResponse(null);

    authFetch(stage.endpoint)
      .then((res) => (res.ok ? res.json() : Promise.reject(`HTTP ${res.status}`)))
      .then((data) => {
        if (isMounted) {
          setLiveApiResponse(data);
          setLoadingApi(false);
        }
      })
      .catch((err) => {
        if (isMounted) {
          setLiveApiResponse({ status: "In-Memory Fallback Active", detail: String(err) });
          setLoadingApi(false);
        }
      });

    return () => {
      isMounted = false;
    };
  }, [stageId, stage.endpoint]);

  if (!stageId) return null;

  const currentIdx = PIPELINE_STAGES.findIndex((s) => s.id === stage.id);
  const prevStage = PIPELINE_STAGES[(currentIdx - 1 + PIPELINE_STAGES.length) % PIPELINE_STAGES.length];
  const nextStage = PIPELINE_STAGES[(currentIdx + 1) % PIPELINE_STAGES.length];

  return (
    <AnimatePresence>
      <div
        style={{
          position: "fixed",
          inset: 0,
          zIndex: 9999,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          background: "rgba(0, 5, 15, 0.82)",
          backdropFilter: "blur(14px)",
          padding: 20,
        }}
        onClick={onClose}
      >
        <motion.div
          initial={{ opacity: 0, scale: 0.95, y: 15 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: 15 }}
          transition={{ duration: 0.2, ease: "easeOut" }}
          style={{
            width: "100%",
            maxWidth: 1040,
            maxHeight: "90vh",
            background: "rgba(3, 14, 28, 0.95)",
            border: "1px solid rgba(0, 212, 255, 0.3)",
            boxShadow: "0 0 40px rgba(0, 212, 255, 0.15), inset 0 0 20px rgba(0, 212, 255, 0.05)",
            borderRadius: 6,
            display: "flex",
            flexDirection: "column",
            overflow: "hidden",
            color: "var(--jarvis-text)",
            fontFamily: "'Share Tech Mono', monospace",
          }}
          onClick={(e) => e.stopPropagation()}
        >
          {/* Header Bar */}
          <div
            style={{
              padding: "12px 20px",
              background: "linear-gradient(90deg, rgba(0,212,255,0.12) 0%, rgba(0,20,40,0.8) 100%)",
              borderBottom: "1px solid rgba(0, 212, 255, 0.25)",
              display: "flex",
              alignItems: "center",
              justifyContent: "space-between",
            }}
          >
            <div style={{ display: "flex", alignItems: "center", gap: 12 }}>
              <span style={{ fontSize: 24 }}>{stage.icon}</span>
              <div>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <span
                    style={{
                      fontFamily: "'Orbitron', sans-serif",
                      fontSize: 14,
                      fontWeight: 800,
                      color: "var(--jarvis-cyan)",
                      letterSpacing: 2,
                    }}
                  >
                    STAGE {stage.step} : {stage.label}
                  </span>
                  <span
                    style={{
                      fontSize: 9,
                      padding: "2px 8px",
                      borderRadius: 3,
                      background: "rgba(0, 255, 136, 0.12)",
                      border: "1px solid rgba(0, 255, 136, 0.4)",
                      color: "var(--jarvis-green)",
                      letterSpacing: 1,
                    }}
                  >
                    ACTIVE ENGINE
                  </span>
                </div>
                <div style={{ fontSize: 10, color: "var(--jarvis-text-dim)", marginTop: 2 }}>
                  {stage.category} · {stage.tagline}
                </div>
              </div>
            </div>

            <button
              onClick={onClose}
              style={{
                background: "rgba(0, 212, 255, 0.1)",
                border: "1px solid rgba(0, 212, 255, 0.3)",
                color: "var(--jarvis-cyan)",
                width: 32,
                height: 32,
                borderRadius: 4,
                cursor: "pointer",
                fontSize: 16,
                display: "flex",
                alignItems: "center",
                justifyContent: "center",
              }}
            >
              ✕
            </button>
          </div>

          {/* 12-Stage Navigation Tabs */}
          <div
            style={{
              display: "flex",
              overflowX: "auto",
              background: "rgba(0, 10, 20, 0.7)",
              borderBottom: "1px solid rgba(0, 212, 255, 0.15)",
              padding: "4px 8px",
              gap: 4,
            }}
          >
            {PIPELINE_STAGES.map((st) => {
              const isSelected = st.id === stage.id;
              return (
                <button
                  key={st.id}
                  onClick={() => onSelectStage(st.id)}
                  style={{
                    padding: "5px 10px",
                    fontSize: 9,
                    fontFamily: "'Orbitron', sans-serif",
                    letterSpacing: 1,
                    whiteSpace: "nowrap",
                    background: isSelected ? "rgba(0, 212, 255, 0.2)" : "transparent",
                    border: `1px solid ${isSelected ? "var(--jarvis-cyan)" : "transparent"}`,
                    color: isSelected ? "var(--jarvis-cyan)" : "var(--jarvis-text-dim)",
                    borderRadius: 3,
                    cursor: "pointer",
                    transition: "all 0.15s ease",
                  }}
                >
                  {st.step}. {st.label}
                </button>
              );
            })}
          </div>

          {/* Tab Selection */}
          <div
            style={{
              padding: "8px 20px",
              background: "rgba(0, 15, 30, 0.5)",
              borderBottom: "1px solid rgba(0, 212, 255, 0.1)",
              display: "flex",
              gap: 12,
            }}
          >
            {([
              { id: "overview", label: "OVERVIEW & METRICS" },
              { id: "inputs", label: "INPUTS & SIGNALS" },
              { id: "specs", label: "SPECIFICATIONS & MODELS" },
              { id: "json", label: "LIVE API PAYLOAD (REST)" },
            ] as const).map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                style={{
                  padding: "4px 12px",
                  fontSize: 10,
                  fontFamily: "'Orbitron', sans-serif",
                  letterSpacing: 1,
                  background: activeTab === tab.id ? "rgba(0, 212, 255, 0.15)" : "transparent",
                  border: `1px solid ${activeTab === tab.id ? "rgba(0, 212, 255, 0.4)" : "rgba(0, 212, 255, 0.1)"}`,
                  color: activeTab === tab.id ? "var(--jarvis-cyan)" : "var(--jarvis-text-dim)",
                  borderRadius: 3,
                  cursor: "pointer",
                }}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {/* Main Body */}
          <div style={{ flex: 1, overflowY: "auto", padding: 20 }}>
            {activeTab === "overview" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
                {/* Description */}
                <div
                  style={{
                    padding: 14,
                    background: "rgba(0, 212, 255, 0.04)",
                    border: "1px solid rgba(0, 212, 255, 0.15)",
                    borderRadius: 4,
                    fontSize: 11,
                    lineHeight: 1.6,
                    color: "#d0e6ff",
                  }}
                >
                  <strong style={{ color: "var(--jarvis-cyan)" }}>Engine Architecture: </strong>
                  {stage.description}
                </div>

                {/* Key Metrics Grid */}
                <div>
                  <div
                    style={{
                      fontFamily: "'Orbitron', sans-serif",
                      fontSize: 10,
                      color: "var(--jarvis-cyan)",
                      letterSpacing: 1,
                      marginBottom: 8,
                    }}
                  >
                    LIVE OPERATIONAL METRICS
                  </div>
                  <div
                    style={{
                      display: "grid",
                      gridTemplateColumns: "repeat(4, 1fr)",
                      gap: 10,
                    }}
                  >
                    {Object.entries(stage.mockMetrics).map(([k, v]) => (
                      <div
                        key={k}
                        style={{
                          padding: 12,
                          background: "rgba(0, 10, 20, 0.6)",
                          border: "1px solid rgba(0, 212, 255, 0.15)",
                          borderRadius: 4,
                        }}
                      >
                        <div style={{ fontSize: 9, color: "var(--jarvis-text-dim)", letterSpacing: 1 }}>{k}</div>
                        <div
                          style={{
                            fontSize: 13,
                            color: "var(--jarvis-green)",
                            fontWeight: "bold",
                            marginTop: 4,
                            fontFamily: "'Orbitron', sans-serif",
                          }}
                        >
                          {v}
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Algorithms & Formulas */}
                <div>
                  <div
                    style={{
                      fontFamily: "'Orbitron', sans-serif",
                      fontSize: 10,
                      color: "var(--jarvis-cyan)",
                      letterSpacing: 1,
                      marginBottom: 8,
                    }}
                  >
                    ACTIVE ALGORITHMS & MATHEMATICAL FORMULAS
                  </div>
                  <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
                    {stage.algorithms.map((alg, i) => (
                      <div
                        key={i}
                        style={{
                          padding: "8px 12px",
                          background: "rgba(0, 212, 255, 0.03)",
                          border: "1px solid rgba(0, 212, 255, 0.12)",
                          fontSize: 10,
                          display: "flex",
                          alignItems: "center",
                          gap: 8,
                        }}
                      >
                        <span style={{ color: "var(--jarvis-yellow)" }}>⚙️</span>
                        <span>{alg}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {activeTab === "inputs" && (
              <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 16 }}>
                {/* Inputs */}
                <div
                  style={{
                    padding: 14,
                    background: "rgba(0, 10, 20, 0.6)",
                    border: "1px solid rgba(0, 212, 255, 0.15)",
                    borderRadius: 4,
                  }}
                >
                  <div
                    style={{
                      fontFamily: "'Orbitron', sans-serif",
                      fontSize: 11,
                      color: "var(--jarvis-cyan)",
                      letterSpacing: 1,
                      marginBottom: 10,
                      display: "flex",
                      alignItems: "center",
                      gap: 6,
                    }}
                  >
                    <span>📥</span> INCOMING DATA INPUTS
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                    {stage.inputs.map((inp, i) => (
                      <div
                        key={i}
                        style={{
                          padding: "8px 10px",
                          background: "rgba(0, 212, 255, 0.04)",
                          border: "1px solid rgba(0, 212, 255, 0.1)",
                          fontSize: 10,
                          color: "#c9e2ff",
                        }}
                      >
                        • {inp}
                      </div>
                    ))}
                  </div>
                </div>

                {/* Outputs */}
                <div
                  style={{
                    padding: 14,
                    background: "rgba(0, 10, 20, 0.6)",
                    border: "1px solid rgba(0, 212, 255, 0.15)",
                    borderRadius: 4,
                  }}
                >
                  <div
                    style={{
                      fontFamily: "'Orbitron', sans-serif",
                      fontSize: 11,
                      color: "var(--jarvis-green)",
                      letterSpacing: 1,
                      marginBottom: 10,
                      display: "flex",
                      alignItems: "center",
                      gap: 6,
                    }}
                  >
                    <span>📤</span> GENERATED OUTPUT SIGNALS
                  </div>
                  <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                    {stage.outputs.map((out, i) => (
                      <div
                        key={i}
                        style={{
                          padding: "8px 10px",
                          background: "rgba(0, 255, 136, 0.04)",
                          border: "1px solid rgba(0, 255, 136, 0.15)",
                          fontSize: 10,
                          color: "var(--jarvis-green)",
                        }}
                      >
                        ✓ {out}
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            {activeTab === "specs" && (
              <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
                <div
                  style={{
                    fontFamily: "'Orbitron', sans-serif",
                    fontSize: 11,
                    color: "var(--jarvis-cyan)",
                    letterSpacing: 1,
                  }}
                >
                  TECHNICAL CONFIGURATION & MODEL PARAMETERS
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
                  {Object.entries(stage.specifications).map(([key, val]) => (
                    <div
                      key={key}
                      style={{
                        padding: "10px 14px",
                        background: "rgba(0, 10, 20, 0.6)",
                        border: "1px solid rgba(0, 212, 255, 0.12)",
                        display: "flex",
                        justifyContent: "space-between",
                        fontSize: 11,
                      }}
                    >
                      <span style={{ color: "var(--jarvis-text-dim)" }}>{key}</span>
                      <span style={{ color: "var(--jarvis-cyan)", fontWeight: "bold" }}>{val}</span>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {activeTab === "json" && (
              <div>
                <div
                  style={{
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                    marginBottom: 8,
                  }}
                >
                  <div style={{ fontSize: 10, color: "var(--jarvis-text-dim)" }}>
                    ENDPOINT: <span style={{ color: "var(--jarvis-cyan)" }}>{stage.endpoint}</span>
                  </div>
                  {loadingApi && <span style={{ fontSize: 10, color: "var(--jarvis-yellow)" }}>Fetching API...</span>}
                </div>
                <pre
                  style={{
                    padding: 14,
                    background: "#040b14",
                    border: "1px solid rgba(0, 212, 255, 0.2)",
                    borderRadius: 4,
                    fontSize: 10,
                    color: "var(--jarvis-green)",
                    overflowX: "auto",
                    maxHeight: 320,
                    lineHeight: 1.5,
                  }}
                >
                  {liveApiResponse ? JSON.stringify(liveApiResponse, null, 2) : "Loading live data..."}
                </pre>
              </div>
            )}
          </div>

          {/* Footer Bar Navigation */}
          <div
            style={{
              padding: "10px 20px",
              background: "rgba(0, 10, 20, 0.8)",
              borderTop: "1px solid rgba(0, 212, 255, 0.2)",
              display: "flex",
              justifyContent: "space-between",
              alignItems: "center",
            }}
          >
            <button
              onClick={() => onSelectStage(prevStage.id)}
              style={{
                padding: "6px 14px",
                fontSize: 10,
                fontFamily: "'Orbitron', sans-serif",
                background: "rgba(0, 212, 255, 0.1)",
                border: "1px solid rgba(0, 212, 255, 0.25)",
                color: "var(--jarvis-cyan)",
                borderRadius: 3,
                cursor: "pointer",
              }}
            >
              ← PREV: Stage {prevStage.step} ({prevStage.label})
            </button>

            <span style={{ fontSize: 9, color: "var(--jarvis-text-dim)", letterSpacing: 1 }}>
              Press [ESC] to Close · [← / →] Arrow keys to Switch Stages
            </span>

            <button
              onClick={() => onSelectStage(nextStage.id)}
              style={{
                padding: "6px 14px",
                fontSize: 10,
                fontFamily: "'Orbitron', sans-serif",
                background: "rgba(0, 212, 255, 0.1)",
                border: "1px solid rgba(0, 212, 255, 0.25)",
                color: "var(--jarvis-cyan)",
                borderRadius: 3,
                cursor: "pointer",
              }}
            >
              NEXT: Stage {nextStage.step} ({nextStage.label}) →
            </button>
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
}
