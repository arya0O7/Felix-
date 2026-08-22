/* Top bar for the Knowledge Explorer — title, search, tabs, graph stats. */

import GraphSearchBar from "../../components/knowledge-graph/GraphSearchBar";
import type { SearchResultItem, GraphAnalyticsOverview } from "../../types/knowledge-graph";
import type { Tab } from "./useKnowledgeGraphData";

interface Props {
  searchResults: SearchResultItem[];
  searching: boolean;
  onSearch: (query: string) => void;
  onSelectResult: (nodeId: string) => void;
  tab: Tab;
  onTabChange: (tab: Tab) => void;
  overview: GraphAnalyticsOverview | null;
}

const TABS: Tab[] = ["graph", "analytics", "causal"];

export default function ExplorerTopBar({
  searchResults,
  searching,
  onSearch,
  onSelectResult,
  tab,
  onTabChange,
  overview,
}: Props) {
  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        padding: "8px 16px",
        background: "#16213e",
        borderBottom: "1px solid #333",
        gap: 12,
      }}
    >
      <h2 style={{ color: "#eee", margin: 0, fontSize: 16 }}>
        🧠 Knowledge Explorer
      </h2>

      <div style={{ flex: 1, maxWidth: 400 }}>
        <GraphSearchBar
          onSearch={onSearch}
          results={searchResults}
          loading={searching}
          onSelectResult={onSelectResult}
        />
      </div>

      <div style={{ display: "flex", gap: 4 }}>
        {TABS.map((t) => (
          <button
            key={t}
            onClick={() => onTabChange(t)}
            style={{
              padding: "4px 12px",
              borderRadius: 4,
              border: "none",
              background: tab === t ? "#4ECDC4" : "#333",
              color: tab === t ? "#111" : "#888",
              fontSize: 12,
              cursor: "pointer",
              textTransform: "capitalize",
            }}
          >
            {t}
          </button>
        ))}
      </div>

      {overview && (
        <div style={{ color: "#888", fontSize: 11, marginLeft: "auto" }}>
          {overview.total_nodes} nodes · {overview.total_relationships} edges
        </div>
      )}
    </div>
  );
}
