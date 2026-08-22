/* Causal-chain tab — direction switcher plus chain viewer. */

import CausalChainViewer from "../../components/knowledge-graph/CausalChainViewer";
import type { CausalChain } from "../../types/knowledge-graph";
import type { CausalMode } from "./useKnowledgeGraphData";

interface Props {
  hasSelection: boolean;
  chain: CausalChain | null;
  mode: CausalMode;
  onModeChange: (mode: CausalMode) => void;
  onReload: () => void;
}

export default function CausalTab({ hasSelection, chain, mode, onModeChange, onReload }: Props) {
  if (!hasSelection) {
    return (
      <div style={{ color: "#888", padding: 20 }}>
        Select a node in the Graph tab, then switch here to view causal chains.
      </div>
    );
  }

  return (
    <>
      <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
        <button
          onClick={() => { onModeChange("cause"); }}
          style={{
            padding: "4px 12px",
            borderRadius: 4,
            border: "none",
            background: mode === "cause" ? "#4ECDC4" : "#333",
            color: mode === "cause" ? "#111" : "#888",
            cursor: "pointer",
          }}
        >
          ← Root Causes
        </button>
        <button
          onClick={() => { onModeChange("impact"); }}
          style={{
            padding: "4px 12px",
            borderRadius: 4,
            border: "none",
            background: mode === "impact" ? "#F7DC6F" : "#333",
            color: mode === "impact" ? "#111" : "#888",
            cursor: "pointer",
          }}
        >
          Impact →
        </button>
        <button
          onClick={onReload}
          style={{
            padding: "4px 12px",
            borderRadius: 4,
            border: "none",
            background: "#C39BD3",
            color: "#111",
            fontWeight: 600,
            cursor: "pointer",
          }}
        >
          Load Chain
        </button>
      </div>
      {chain && <CausalChainViewer chain={chain} mode={mode} />}
    </>
  );
}
