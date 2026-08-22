/* Knowledge Explorer — Main Page (Phase 18). */

import { useState, useEffect } from "react";
import GraphCanvas from "../components/knowledge-graph/GraphCanvas";
import GraphNodeDetail from "../components/knowledge-graph/GraphNodeDetail";
import GraphControls from "../components/knowledge-graph/GraphControls";
import GraphAnalyticsPanel from "../components/knowledge-graph/GraphAnalyticsPanel";
import ExplorerTopBar from "./knowledge-explorer/ExplorerTopBar";
import CausalTab from "./knowledge-explorer/CausalTab";
import { useKnowledgeGraphData, type Tab } from "./knowledge-explorer/useKnowledgeGraphData";

export default function KnowledgeExplorer() {
  const data = useKnowledgeGraphData();
  const { handleLoadCausal } = data;
  const [tab, setTab] = useState<Tab>("graph");
  const [depth, setDepth] = useState(2);
  const [nodeTypeFilter, setNodeTypeFilter] = useState<string[]>([]);
  const [domainFilter, setDomainFilter] = useState<string[]>([]);

  // Auto load causal chain when tab switches to causal
  useEffect(() => {
    if (tab === "causal") {
      handleLoadCausal();
    }
  }, [tab, handleLoadCausal]);

  // Filter nodes based on domain/type filters
  const filteredNodes = data.nodes.filter((n) => {
    if (domainFilter.length > 0 && !domainFilter.includes(n.domain)) return false;
    if (nodeTypeFilter.length > 0 && !nodeTypeFilter.includes(n.node_type)) return false;
    return true;
  });
  const displayNodes = filteredNodes.length > 0 ? filteredNodes : data.nodes;

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100vh", background: "#1a1a2e" }}>
      <ExplorerTopBar
        searchResults={data.searchResults}
        searching={data.searching}
        onSearch={data.handleSearch}
        onSelectResult={data.handleSelectNode}
        tab={tab}
        onTabChange={setTab}
        overview={data.overview}
      />


      {/* Main content */}
      <div style={{ display: "flex", flex: 1, overflow: "hidden" }}>
        {/* Left panel: controls */}
        {tab === "graph" && (
          <div style={{ width: 220, padding: 8, borderRight: "1px solid #333", overflowY: "auto" }}>
            <GraphControls
              depth={depth}
              onDepthChange={setDepth}
              nodeTypeFilter={nodeTypeFilter}
              onNodeTypeFilterChange={setNodeTypeFilter}
              domainFilter={domainFilter}
              onDomainFilterChange={setDomainFilter}
            />

            {data.loading && (
              <div style={{ color: "#888", fontSize: 12, textAlign: "center", padding: 20 }}>
                Loading graph...
              </div>
            )}
          </div>
        )}

        {/* Center: graph canvas / analytics / causal */}
        <div style={{ flex: 1, overflow: "auto" }}>
          {tab === "graph" && (
            <GraphCanvas
              nodes={displayNodes}
              relationships={data.relationships}
              selectedNodeId={data.selectedNodeId}
              onSelectNode={data.handleSelectNode}
              width={Math.max(600, window.innerWidth - 600)}
              height={window.innerHeight - 100}
            />
          )}

          {tab === "analytics" && (
            <div style={{ padding: 16, maxWidth: 600 }}>
              <GraphAnalyticsPanel
                overview={data.overview}
                evidence={data.evidence}
                paths={data.paths}
                loading={data.loading}
              />
            </div>
          )}

          {tab === "causal" && (
            <div style={{ padding: 16, maxWidth: 500 }}>
              <CausalTab
                hasSelection={Boolean(data.selectedNodeId)}
                chain={data.causalChain}
                mode={data.causalMode}
                onModeChange={(mode) => {
                  data.handleLoadCausal(mode);
                }}
                onReload={() => data.handleLoadCausal()}
              />
            </div>
          )}
        </div>

        {/* Right panel: node detail */}
        {data.selectedNode && (
          <GraphNodeDetail
            node={data.selectedNode}
            relationships={data.nodeRels}
            onClose={data.closeDetail}
            onNavigate={data.handleSelectNode}
          />
        )}
      </div>
    </div>
  );
}
