/* Semantic Search Bar (Phase 18). */

import { useState } from "react";
import type { SearchResultItem } from "../../types/knowledge-graph";

interface Props {
  onSearch: (query: string) => void;
  results: SearchResultItem[];
  loading: boolean;
  onSelectResult: (nodeId: string) => void;
}

export default function GraphSearchBar({
  onSearch,
  results,
  loading,
  onSelectResult,
}: Props) {
  const [query, setQuery] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (query.trim()) onSearch(query.trim());
  };

  return (
    <div style={{ position: "relative" }}>
      <form onSubmit={handleSubmit} style={{ display: "flex", gap: 8 }}>
        <input
          type="text"
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="Search the knowledge graph..."
          style={{
            flex: 1,
            padding: "8px 12px",
            borderRadius: 6,
            border: "1px solid #444",
            background: "#1a1a2e",
            color: "#eee",
            fontSize: 14,
          }}
        />
        <button
          type="submit"
          disabled={loading}
          style={{
            padding: "8px 16px",
            borderRadius: 6,
            border: "none",
            background: "#4ECDC4",
            color: "#111",
            fontWeight: 600,
            cursor: loading ? "wait" : "pointer",
          }}
        >
          {loading ? "..." : "Search"}
        </button>
      </form>

      {results.length > 0 && (
        <div
          style={{
            position: "absolute",
            top: "100%",
            left: 0,
            right: 0,
            background: "#16213e",
            border: "1px solid #444",
            borderRadius: 6,
            marginTop: 4,
            maxHeight: 300,
            overflowY: "auto",
            zIndex: 100,
          }}
        >
          {results.map((r) => (
            <div
              key={r.node.id}
              onClick={() => {
                onSelectResult(r.node.id);
                setQuery(r.node.label);
              }}
              style={{
                padding: "8px 12px",
                borderBottom: "1px solid #333",
                cursor: "pointer",
              }}
            >
              <div style={{ color: "#eee", fontSize: 13 }}>
                {r.node.label}
              </div>
              <div style={{ color: "#888", fontSize: 11 }}>
                <span
                  style={{
                    background: "#333",
                    padding: "1px 6px",
                    borderRadius: 3,
                    marginRight: 6,
                  }}
                >
                  {r.node.node_type}
                </span>
                {r.node.domain}
              </div>
              {r.highlight && (
                <div
                  style={{ color: "#aaa", fontSize: 11, marginTop: 4 }}
                  dangerouslySetInnerHTML={{ __html: r.highlight }}
                />
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
