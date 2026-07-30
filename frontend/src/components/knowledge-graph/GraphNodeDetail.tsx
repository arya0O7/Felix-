/* Node Detail Side Panel (Phase 18). */

import type {
  GraphNode,
  GraphRelationship,
} from "../../types/knowledge-graph";

interface Props {
  node: GraphNode | null;
  relationships: GraphRelationship[];
  onClose: () => void;
  onNavigate: (nodeId: string) => void;
}

export default function GraphNodeDetail({
  node,
  relationships,
  onClose,
  onNavigate,
}: Props) {
  if (!node) return null;

  const inbound = relationships.filter((r) => r.target_node_id === node.id);
  const outbound = relationships.filter((r) => r.source_node_id === node.id);

  return (
    <div
      style={{
        width: 340,
        background: "#16213e",
        borderLeft: "1px solid #333",
        height: "100%",
        overflowY: "auto",
        padding: 16,
        fontFamily: "monospace",
      }}
    >
      {/* Header */}
      <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
        <h3 style={{ color: "#eee", margin: 0, fontSize: 14 }}>{node.label}</h3>
        <button
          onClick={onClose}
          style={{
            background: "none",
            border: "none",
            color: "#888",
            cursor: "pointer",
            fontSize: 18,
          }}
        >
          ×
        </button>
      </div>

      {/* Metadata */}
      <div style={{ marginTop: 12, color: "#aaa", fontSize: 12 }}>
        <div>
          <strong>ID:</strong>{" "}
          <span style={{ color: "#ddd" }}>{node.id}</span>
        </div>
        <div>
          <strong>Type:</strong>{" "}
          <span style={{ color: "#4ECDC4" }}>{node.node_type}</span>
        </div>
        <div>
          <strong>Domain:</strong>{" "}
          <span style={{ color: "#F7DC6F" }}>{node.domain}</span>
        </div>
        <div>
          <strong>Created:</strong>{" "}
          {new Date(node.created_at).toLocaleString()}
        </div>
      </div>

      {/* Properties */}
      <div style={{ marginTop: 16 }}>
        <h4 style={{ color: "#ccc", fontSize: 12, margin: "0 0 6px" }}>Properties</h4>
        <pre
          style={{
            background: "#0f3460",
            padding: 8,
            borderRadius: 4,
            fontSize: 11,
            color: "#aaa",
            maxHeight: 160,
            overflowY: "auto",
            whiteSpace: "pre-wrap",
          }}
        >
          {JSON.stringify(node.properties, null, 2)}
        </pre>
      </div>

      {/* Inbound Relationships */}
      {inbound.length > 0 && (
        <div style={{ marginTop: 16 }}>
          <h4 style={{ color: "#ccc", fontSize: 12, margin: "0 0 6px" }}>
            ← Incoming ({inbound.length})
          </h4>
          {inbound.map((rel) => (
            <div
              key={rel.id}
              onClick={() => onNavigate(rel.source_node_id)}
              style={{
                padding: "4px 8px",
                background: "#0f3460",
                borderRadius: 4,
                marginBottom: 4,
                cursor: "pointer",
                fontSize: 11,
                color: "#ddd",
              }}
            >
              <span style={{ color: "#4ECDC4" }}>{rel.relationship_type}</span>
              {" ← "}
              {rel.source_node_id.slice(0, 16)}
              <span style={{ color: "#666", marginLeft: 6 }}>
                w={rel.weight.toFixed(2)}
              </span>
            </div>
          ))}
        </div>
      )}

      {/* Outbound Relationships */}
      {outbound.length > 0 && (
        <div style={{ marginTop: 16 }}>
          <h4 style={{ color: "#ccc", fontSize: 12, margin: "0 0 6px" }}>
            Outgoing → ({outbound.length})
          </h4>
          {outbound.map((rel) => (
            <div
              key={rel.id}
              onClick={() => onNavigate(rel.target_node_id)}
              style={{
                padding: "4px 8px",
                background: "#0f3460",
                borderRadius: 4,
                marginBottom: 4,
                cursor: "pointer",
                fontSize: 11,
                color: "#ddd",
              }}
            >
              <span style={{ color: "#F7DC6F" }}>{rel.relationship_type}</span>
              {" → "}
              {rel.target_node_id.slice(0, 16)}
              <span style={{ color: "#666", marginLeft: 6 }}>
                w={rel.weight.toFixed(2)}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
