/* Analytics Dashboard Panel (Phase 18). */

import type {
  GraphAnalyticsOverview,
  EvidenceInfluence,
  DecisionPathPattern,
} from "../../types/knowledge-graph";

interface Props {
  overview: GraphAnalyticsOverview | null;
  evidence: EvidenceInfluence[];
  paths: DecisionPathPattern[];
  loading: boolean;
}

const COLORS = [
  "#4ECDC4", "#45B7D1", "#F7DC6F", "#FF6B6B",
  "#C39BD3", "#F0B27A", "#3498DB", "#2ECC71",
];

export default function GraphAnalyticsPanel({
  overview,
  evidence,
  paths,
  loading,
}: Props) {
  if (loading) return <div style={{ color: "#888" }}>Loading analytics...</div>;

  return (
    <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
      {/* Stats cards */}
      {overview && (
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
          <StatCard label="Total Nodes" value={overview.total_nodes} color="#4ECDC4" />
          <StatCard label="Total Relationships" value={overview.total_relationships} color="#F7DC6F" />
          <StatCard label="Node Types" value={Object.keys(overview.nodes_by_type).length} color="#45B7D1" />
          <StatCard label="Rel Types" value={Object.keys(overview.relationships_by_type).length} color="#C39BD3" />
        </div>
      )}

      {/* Nodes by Domain */}
      {overview && (
        <div>
          <h4 style={{ color: "#ccc", fontSize: 12, margin: "0 0 6px" }}>
            Nodes by Domain
          </h4>
          <div style={{ display: "flex", flexDirection: "column", gap: 3 }}>
            {Object.entries(overview.nodes_by_domain)
              .sort((a, b) => b[1] - a[1])
              .slice(0, 8)
              .map(([domain, count], i) => (
                <div key={domain} style={{ display: "flex", alignItems: "center", gap: 6 }}>
                  <div
                    style={{
                      width: 10,
                      height: 10,
                      borderRadius: 2,
                      background: COLORS[i % COLORS.length],
                    }}
                  />
                  <span style={{ color: "#aaa", fontSize: 11, flex: 1 }}>
                    {domain}
                  </span>
                  <span style={{ color: "#ddd", fontSize: 11, fontWeight: 600 }}>
                    {count}
                  </span>
                  <div
                    style={{
                      width: 60,
                      height: 4,
                      background: "#333",
                      borderRadius: 2,
                      overflow: "hidden",
                    }}
                  >
                    <div
                      style={{
                        width: `${Math.min(100, (count / Math.max(...Object.values(overview.nodes_by_domain), 1)) * 100)}%`,
                        height: "100%",
                        background: COLORS[i % COLORS.length],
                      }}
                    />
                  </div>
                </div>
              ))}
          </div>
        </div>
      )}

      {/* Top Evidence */}
      {evidence.length > 0 && (
        <div>
          <h4 style={{ color: "#ccc", fontSize: 12, margin: "0 0 6px" }}>
            Top Influential Evidence
          </h4>
          {evidence.slice(0, 5).map((e, i) => (
            <div
              key={e.node.id}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 8,
                padding: "4px 0",
                borderBottom: "1px solid #333",
              }}
            >
              <span style={{ color: "#666", fontSize: 10, width: 16 }}>{i + 1}</span>
              <div style={{ flex: 1 }}>
                <div style={{ color: "#ddd", fontSize: 11 }}>{e.node.label}</div>
                <div style={{ color: "#888", fontSize: 10 }}>
                  {e.scenarios_supported} scenarios · {e.decisions_informed} decisions
                </div>
              </div>
              <span
                style={{
                  background: "#4ECDC4",
                  color: "#111",
                  padding: "2px 6px",
                  borderRadius: 3,
                  fontSize: 10,
                  fontWeight: 600,
                }}
              >
                {e.downstream_connections}
              </span>
            </div>
          ))}
        </div>
      )}

      {/* Decision Path Patterns */}
      {paths.length > 0 && (
        <div>
          <h4 style={{ color: "#ccc", fontSize: 12, margin: "0 0 6px" }}>
            Common Decision Paths
          </h4>
          {paths.slice(0, 5).map((p, i) => (
            <div
              key={i}
              style={{
                padding: "6px 8px",
                background: "#0f3460",
                borderRadius: 4,
                marginBottom: 4,
              }}
            >
              <div style={{ color: "#ddd", fontSize: 11 }}>
                {p.path_types.join(" → ")}
              </div>
              <div style={{ color: "#888", fontSize: 10 }}>
                frequency: {p.frequency} · avg weight: {p.avg_weight.toFixed(2)}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

function StatCard({
  label,
  value,
  color,
}: {
  label: string;
  value: number;
  color: string;
}) {
  return (
    <div
      style={{
        background: "#0f3460",
        padding: "10px 12px",
        borderRadius: 6,
        borderLeft: `3px solid ${color}`,
      }}
    >
      <div style={{ color: "#888", fontSize: 10, textTransform: "uppercase" }}>
        {label}
      </div>
      <div style={{ color: "#eee", fontSize: 20, fontWeight: 700 }}>
        {value.toLocaleString()}
      </div>
    </div>
  );
}
