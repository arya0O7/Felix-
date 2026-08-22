/* Data layer for the Knowledge Explorer page. */

import { useState, useEffect, useCallback } from "react";
import {
  getOverview,
  getNodeRelationships,
  getNode,
  listNodes,
  searchGraph,
  getInfluentialEvidence,
  getDecisionPaths,
  getCausalChain,
} from "../../api/knowledge-graph";
import type {
  GraphNode,
  GraphRelationship,
  GraphAnalyticsOverview,
  EvidenceInfluence,
  DecisionPathPattern,
  SearchResultItem,
  CausalChain,
} from "../../types/knowledge-graph";

export type CausalMode = "cause" | "impact";
export type Tab = "graph" | "analytics" | "causal";

/** Load the relationships of the first N nodes to seed the canvas. */
async function seedRelationships(nodes: GraphNode[]): Promise<GraphRelationship[]> {
  const allRels: GraphRelationship[] = [];
  for (const n of nodes.slice(0, 20)) {
    const rels = await getNodeRelationships(n.id, "both");
    allRels.push(...rels);
  }
  return allRels;
}

export function useKnowledgeGraphData() {
  const [nodes, setNodes] = useState<GraphNode[]>([]);
  const [relationships, setRelationships] = useState<GraphRelationship[]>([]);
  const [selectedNodeId, setSelectedNodeId] = useState<string | null>(null);
  const [selectedNode, setSelectedNode] = useState<GraphNode | null>(null);
  const [nodeRels, setNodeRels] = useState<GraphRelationship[]>([]);
  const [searchResults, setSearchResults] = useState<SearchResultItem[]>([]);
  const [overview, setOverview] = useState<GraphAnalyticsOverview | null>(null);
  const [evidence, setEvidence] = useState<EvidenceInfluence[]>([]);
  const [paths, setPaths] = useState<DecisionPathPattern[]>([]);
  const [causalChain, setCausalChain] = useState<CausalChain | null>(null);
  const [causalMode, setCausalMode] = useState<CausalMode>("cause");
  const [loading, setLoading] = useState(true);
  const [searching, setSearching] = useState(false);

  // Load overview + initial subgraph
  useEffect(() => {
    let mounted = true;
    const load = async () => {
      setLoading(true);
      try {
        if (!mounted) return;
        setOverview(await getOverview());
        const topNodes = await listNodes({ limit: 100 });
        if (!mounted) return;
        setNodes(topNodes);
        if (topNodes.length > 0) {
          setRelationships(await seedRelationships(topNodes));
        }
        setEvidence(await getInfluentialEvidence(10));
        setPaths(await getDecisionPaths(8));
      } catch (e) {
        console.error("Failed to load graph:", e);
      } finally {
        if (mounted) setLoading(false);
      }
    };
    load();
    return () => { mounted = false; };
  }, []);

  // Select node — pulls detail and merges its relationships into the canvas.
  const handleSelectNode = useCallback(async (nodeId: string) => {
    setSelectedNodeId(nodeId);
    try {
      const [node, rels, allNodes] = await Promise.all([
        getNode(nodeId),
        getNodeRelationships(nodeId, "both"),
        listNodes({ limit: 100 }),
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

  // Search — auto-selects the first hit so it shows on the canvas.
  const handleSearch = useCallback(async (query: string) => {
    setSearching(true);
    try {
      const result = await searchGraph(query, 15);
      setSearchResults(result.results);
      if (result.results && result.results.length > 0) {
        await handleSelectNode(result.results[0].node.id);
      }
    } finally {
      setSearching(false);
    }
  }, [handleSelectNode]);

  // Causal chain for the selected node (or the default decision candidate).
  const handleLoadCausal = useCallback(async (
    explicitMode?: CausalMode
  ) => {
    const mode = explicitMode ?? causalMode;
    if (explicitMode && explicitMode !== causalMode) {
      setCausalMode(explicitMode);
    }
    const targetId = selectedNodeId || "decision_candidate";
    if (!selectedNodeId) setSelectedNodeId(targetId);
    try {
      setCausalChain(await getCausalChain(targetId, mode));
    } catch (e) {
      console.error("Failed to load causal chain:", e);
    }
  }, [selectedNodeId, causalMode]);

  const closeDetail = useCallback(() => {
    setSelectedNode(null);
    setSelectedNodeId(null);
  }, []);

  return {
    // graph data
    nodes,
    relationships,
    selectedNodeId,
    selectedNode,
    nodeRels,
    searchResults,
    overview,
    evidence,
    paths,
    causalChain,
    causalMode,
    loading,
    searching,
    // actions
    handleSelectNode,
    handleSearch,
    handleLoadCausal,
    closeDetail,
  };
}
