/* Knowledge Explorer — Main Page (Phase 18). */

import { useState, useEffect, useCallback } from "react";
import GraphCanvas from "../components/knowledge-graph/GraphCanvas";
import GraphNodeDetail from "../components/knowledge-graph/GraphNodeDetail";
import GraphSearchBar from "../components/knowledge-graph/GraphSearchBar";
import GraphControls from "../components/knowledge-graph/GraphControls";
import GraphAnalyticsPanel from "../components/knowledge-graph/GraphAnalyticsPanel";
import CausalChainViewer from "../components/knowledge-graph/CausalChainViewer";
import {
  getOverview,
  getNodeRelationships,
  getNode,
  searchGraph,
  getInfluentialEvidence,
  getDecisionPaths,
  getCausalChain,
} from "../api/knowledge-graph";
import type {
  GraphNode,
  GraphRelationship,
  GraphAnalyticsOverview,
  EvidenceInfluence,
  DecisionPathPattern,
  SearchResultItem,
  CausalChain,
} from "../types/knowledge-graph";

type Tab = "graph" | "analytics" | "causal";

export default function KnowledgeExplorer() {
  // State
  const [nodes, setNodes] = useState<GraphNode[]>([]);
  const [relationships, setRelationships] = useState<GraphRelationship[]>([]);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [nodeRels, setNodeRels] = useState<GraphRelationship[]>([]);
  const [depth, setDepth] = useState(2);
  const [nodeTypeFilter, setNodeTypeFilter] = useState<string[]>([]);
  const [domainFilter, setDomainFilter] = useState<string[]>([]);
  const [searchResults, setSearchResults] = useState<SearchResultItem[]>([]);
  const [overview, setOverview] = useState<GraphAnalyticsOverview | null>(null);
  const [evidence, setEvidence] = useState<EvidenceInfluence[]>([]);
  const [paths, setPaths] = useState<DecisionPathPattern[]>([]);
  const [causalChain, setCausalChain] = useState<CausalChain | null>(null);
  const [causalMode, setCausalMode] = useState<"cause" | "impact">("cause");
  const [tab, setTab] = useState<Tab>("graph");
  const [loading, setLoading] = useState(true);
  const [searching, setSearching] = useState(false);

  // Load overview + initial subgraph
  useEffect(() => {
    const load = async () => {
      setLoading(true);
      try {
        const ov = await getOverview();
        setOverview(ov);

        // Load first instrument node as center, or just list all nodes
        const topNodes = await import("../api/knowledge-graph").then((m) =>
          m.listNodes({ limit: 100 })
        );
        setNodes(topNodes);

        // Load relationships for visible nodes
        if (topNodes.length > 0) {
          const allRels: GraphRelationship[] = [];
          for (const n of topNodes.slice(0, 20)) {
            const rels = await getNodeRelationships(n.id, "both");
            allRels.push(...rels);
          }
          setRelationships(allRels);
        }

        const ev = await getInfluentialEvidence(10);
        setEvidence(ev);
        const pa = await getDecisionPaths(8);
        setPaths(pa);
      } catch (e) {
        console.error("Failed to load graph:", e);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  // Select node
  const handleSelectNode = useCallback(async (nodeId: string) => {
    setSelectedNodeId(nodeId);
    try {
      const [node, rels, allNodes] = await Promise.all([
        getNode(nodeId),
        getNodeRelationships(nodeId, "both"),
        import("../api/knowledge-graph").then((m) => m.listNodes({ limit: 100 })),
      ]);
      setSelectedNode(node);
      setNodeRels(rels);
      if (allNodes && allNodes.length > 0) {
        setNodes(allNodes);
      }
      if (rels && rels.length > 0) {
        setRelationships((prev) => {
          const existingIds = new Set(prev.map((r) => r.id));
          const newRels = rels.filter((r) => !existingIds.has(r.id));
          return [...prev, ...newRels];
        });
      }
    } catch (e) {
      console.error("Failed to select node:", e);
    }
  }, []);

  // Search
  const handleSearch = useCallback(async (query: string) => {
    setSearching(true);
    try {
      const result = await searchGraph(query, 15);
      setSearchResults(result.results);
      if (result.results && result.results.length > 0) {
        // Auto-select first matching result to display on graph canvas
        handleSelectNode(result.results[0].node.id);
      }
    } finally {
      setSearching(false);
    }
  }, [handleSelectNode]);

  // Causal chain
  const handleLoadCausal = useCallback(async () => {
    const targetId = selectedNodeId || "decision_candidate";
    if (!selectedNodeId) setSelectedNodeId(targetId);
    try {
      const chain = await getCausalChain(targetId, causalMode);
      setCausalChain(chain);
    } catch (e) {
      console.error("Failed to load causal chain:", e);
    }
  }, [selectedNodeId, causalMode]);

  // Auto load causal chain when tab switches to causal
  useEffect(() => {
    if (tab === "causal") {
      handleLoadCausal();
    }
  }, [tab, handleLoadCausal]);

  // Filter nodes based on domain/type filters
  const filteredNodes = nodes.filter((n) => {
    if (domainFilter.length > 0 && !domainFilter.includes(n.domain)) return false;
    if (nodeTypeFilter.length > 0 && !nodeTypeFilter.includes(n.node_type)) return false;
    return true;
  });

  const displayNodes = filteredNodes.length > 0 ? filteredNodes : nodes;

  return (
    <div style={{ display: "flex", flexDirection: "column", height: "100vh", background: "#1a1a2e" }}>
      {/* Top bar */}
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

        {/* Search */}
        <div style={{ flex: 1, maxWidth: 400 }}>
          <GraphSearchBar
            onSearch={handleSearch}
            results={searchResults}
            loading={searching}
            onSelectResult={handleSelectNode}
          />
        </div>

        {/* Tab switcher */}
        <div style={{ display: "flex", gap: 4 }}>
          {(["graph", "analytics", "causal"] as Tab[]).map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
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

        {/* Stats */}
        {overview && (
          <div style={{ color: "#888", fontSize: 11, marginLeft: "auto" }}>
            {overview.total_nodes} nodes · {overview.total_relationships} edges
          </div>
        )}
      </div>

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

            {loading && (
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
              relationships={relationships}
              selectedNodeId={selectedNodeId}
              onSelectNode={handleSelectNode}
              width={Math.max(600, window.innerWidth - 600)}
              height={window.innerHeight - 100}
            />
          )}

          {tab === "analytics" && (
            <div style={{ padding: 16, maxWidth: 600 }}>
              <GraphAnalyticsPanel
                overview={overview}
                evidence={evidence}
                paths={paths}
                loading={loading}
              />
            </div>
          )}

          {tab === "causal" && (
            <div style={{ padding: 16, maxWidth: 500 }}>
              {!selectedNodeId ? (
                <div style={{ color: "#888", padding: 20 }}>
                  Select a node in the Graph tab, then switch here to view causal chains.
                </div>
              ) : (
                <>
                  <div style={{ display: "flex", gap: 8, marginBottom: 12 }}>
                    <button
                      onClick={() => { setCausalMode("cause"); }}
                      style={{
                        padding: "4px 12px",
                        borderRadius: 4,
                        border: "none",
                        background: causalMode === "cause" ? "#4ECDC4" : "#333",
                        color: causalMode === "cause" ? "#111" : "#888",
                        cursor: "pointer",
                      }}
                    >
                      ← Root Causes
                    </button>
                    <button
                      onClick={() => { setCausalMode("impact"); }}
                      style={{
                        padding: "4px 12px",
                        borderRadius: 4,
                        border: "none",
                        background: causalMode === "impact" ? "#F7DC6F" : "#333",
                        color: causalMode === "impact" ? "#111" : "#888",
                        cursor: "pointer",
                      }}
                    >
                      Impact →
                    </button>
                    <button
                      onClick={handleLoadCausal}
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
                  {causalChain && (
                    <CausalChainViewer chain={causalChain} mode={causalMode} />
                  )}
                </>
              )}
            </div>
          )}
        </div>

        {/* Right panel: node detail */}
        {selectedNode && (
          <GraphNodeDetail
            node={selectedNode}
            relationships={nodeRels}
            onClose={() => { setSelectedNode(null); setSelectedNodeId(null); }}
            onNavigate={handleSelectNode}
          />
        )}
      </div>
    </div>
  );
}
