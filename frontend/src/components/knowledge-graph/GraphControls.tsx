/* Graph Controls Panel (Phase 18). */

interface Props {
  depth: number;
  onDepthChange: (depth: number) => void;
  nodeTypeFilter: string[];
  onNodeTypeFilterChange: (types: string[]) => void;
  domainFilter: string[];
  onDomainFilterChange: (domains: string[]) => void;
}

const NODE_TYPES = [
  "instrument", "candle", "structure_snapshot", "bos", "choch",
  "order_block", "fvg", "liquidity_sweep",
  "market_context", "evidence_item", "scenario", "decision",
  "trade_candidate", "risk_approval", "strategy", "digital_twin_report",
  "execution_order", "position", "audit_record", "experiment",
  "system_alert", "config_version", "report",
];

const DOMAINS = [
  "market_data", "market_structure", "smart_money", "market_context",
  "evidence", "scenarios", "decision", "risk", "strategy",
  "digital_twin", "audit", "execution", "paper",
  "research", "mission_control",
];

export default function GraphControls({
  depth,
  onDepthChange,
  nodeTypeFilter,
  onNodeTypeFilterChange,
  domainFilter,
  onDomainFilterChange,
}: Props) {
  const toggleType = (t: string) => {
    onNodeTypeFilterChange(
      nodeTypeFilter.includes(t)
        ? nodeTypeFilter.filter((x) => x !== t)
        : [...nodeTypeFilter, t]
    );
  };

  const toggleDomain = (d: string) => {
    onDomainFilterChange(
      domainFilter.includes(d)
        ? domainFilter.filter((x) => x !== d)
        : [...domainFilter, d]
    );
  };

  return (
    <div
      style={{
        background: "#16213e",
        padding: 12,
        borderRadius: 6,
        marginBottom: 8,
      }}
    >
      {/* Depth slider */}
      <div style={{ marginBottom: 10 }}>
        <label style={{ color: "#ccc", fontSize: 12 }}>
          Depth: {depth}
        </label>
        <input
          type="range"
          min={1}
          max={5}
          value={depth}
          onChange={(e) => onDepthChange(Number(e.target.value))}
          style={{ width: "100%" }}
        />
      </div>

      {/* Domain toggles */}
      <div style={{ marginBottom: 10 }}>
        <div style={{ color: "#aaa", fontSize: 11, marginBottom: 4 }}>
          Domains
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 4 }}>
          {DOMAINS.map((d) => (
            <button
              key={d}
              onClick={() => toggleDomain(d)}
              style={{
                padding: "2px 8px",
                borderRadius: 4,
                border: "none",
                background: domainFilter.includes(d) ? "#4ECDC4" : "#333",
                color: domainFilter.includes(d) ? "#111" : "#888",
                fontSize: 10,
                cursor: "pointer",
              }}
            >
              {d}
            </button>
          ))}
        </div>
      </div>

      {/* Node type toggles */}
      <div>
        <div style={{ color: "#aaa", fontSize: 11, marginBottom: 4 }}>
          Node Types
        </div>
        <div
          style={{
            display: "flex",
            flexWrap: "wrap",
            gap: 3,
            maxHeight: 80,
            overflowY: "auto",
          }}
        >
          {NODE_TYPES.map((t) => (
            <button
              key={t}
              onClick={() => toggleType(t)}
              style={{
                padding: "2px 6px",
                borderRadius: 3,
                border: "none",
                background: nodeTypeFilter.includes(t) ? "#F7DC6F" : "#222",
                color: nodeTypeFilter.includes(t) ? "#111" : "#666",
                fontSize: 9,
                cursor: "pointer",
              }}
            >
              {t}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
