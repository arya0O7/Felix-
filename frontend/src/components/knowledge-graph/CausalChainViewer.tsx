/* Causal Chain Step-by-Step Visualization (Phase 18). */

import type { CausalChain } from "../../types/knowledge-graph";

interface Props {
  chain: CausalChain;
  mode: "cause" | "impact";
}

const CAUSALITY_COLORS: Record<string, string> = {
  direct: "#4ECDC4",
  contributing: "#F7DC6F",
  contextual: "#C39BD3",
};

export default function CausalChainViewer({ chain, mode }: Props) {
  if (chain.chain.length === 0) {
    return (
      <div style={{ color: "#888", padding: 16 }}>
        No causal {mode === "cause" ? "causes" : "impacts"} found for this node.
      </div>
    );
  }

  return (
    <div style={{ padding: 12 }}>
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
        <h4 style={{ color: "#ccc", margin: 0, fontSize: 13 }}>
          {mode === "cause" ? "← Root Cause Chain" : "Impact Chain →"}
        </h4>
        <span style={{ color: "#666", fontSize: 11 }}>
          {chain.chain.length} steps · confidence: {(chain.confidence * 100).toFixed(0)}%
        </span>
      </div>

      {/* Target node */}
      <div
        style={{
          padding: "8px 12px",
          background: "#0f3460",
          borderRadius: 6,
          borderLeft: "3px solid #4ECDC4",
          marginBottom: 8,
        }}
      >
        <div style={{ color: "#4ECDC4", fontSize: 10, textTransform: "uppercase" }}>
          Target
        </div>
        <div style={{ color: "#eee", fontSize: 12 }}>
          {chain.target_node_id}
        </div>
      </div>

      {/* Chain steps */}
      {chain.chain.map((step, i) => {
        const color = CAUSALITY_COLORS[step.causality_type] ?? "#888";
        return (
          <div key={i} style={{ display: "flex", alignItems: "flex-start", gap: 8, marginBottom: 4 }}>
            {/* Arrow + connector */}
            <div
              style={{
                display: "flex",
                flexDirection: "column",
                alignItems: "center",
                minWidth: 20,
              }}
            >
              <div
                style={{
                  width: 8,
                  height: 8,
                  borderRadius: "50%",
                  background: color,
                }}
              />
              {i < chain.chain.length - 1 && (
                <div style={{ width: 1, height: 20, background: "#444" }} />
              )}
            </div>

            {/* Step content */}
            <div
              style={{
                flex: 1,
                background: "#16213e",
                padding: "6px 10px",
                borderRadius: 4,
                marginBottom: 4,
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between" }}>
                <span style={{ color: "#eee", fontSize: 11 }}>
                  {step.node.label}
                </span>
                <span
                  style={{
                    fontSize: 9,
                    padding: "1px 4px",
                    borderRadius: 3,
                    background: color,
                    color: "#111",
                  }}
                >
                  {step.causality_type}
                </span>
              </div>
              <div style={{ color: "#888", fontSize: 10, marginTop: 2 }}>
                {step.relationship.relationship_type} · weight: {step.weight.toFixed(2)}
              </div>
            </div>
          </div>
        );
      })}
    </div>
  );
}
