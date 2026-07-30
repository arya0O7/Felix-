/* Knowledge Graph API client (Phase 18). */

import type {
  GraphNode,
  GraphRelationship,
  GraphPathResult,
  GraphSubgraph,
  SearchResult,
  GraphAnalyticsOverview,
  EvidenceInfluence,
  DecisionPathPattern,
  RejectionAnalysis,
  TemporalActivity,
  CausalChain,
  DecisionExplanation,
  TradeLineage,
  GraphRelationshipHistory,
} from "../types/knowledge-graph";

const BASE = "/api/v1/graph";

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json();
}

// --- Nodes ---

export async function getNode(nodeId: string): Promise<GraphNode> {
  return fetchJson<GraphNode>(`${BASE}/node/${encodeURIComponent(nodeId)}`);
}

export async function listNodes(params: {
  node_types?: string;
  domains?: string;
  limit?: number;
  offset?: number;
} = {}): Promise<GraphNode[]> {
  const qs = new URLSearchParams();
  if (params.node_types) qs.set("node_types", params.node_types);
  if (params.domains) qs.set("domains", params.domains);
  if (params.limit) qs.set("limit", String(params.limit));
  if (params.offset) qs.set("offset", String(params.offset));
  const q = qs.toString();
  return fetchJson<GraphNode[]>(`${BASE}/nodes${q ? `?${q}` : ""}`);
}

export async function getNodeNeighbors(
  nodeId: string,
  depth = 1,
  direction: "in" | "out" | "both" = "both"
): Promise<GraphSubgraph> {
  return fetchJson<GraphSubgraph>(
    `${BASE}/node/${encodeURIComponent(nodeId)}/neighbors?depth=${depth}&direction=${direction}`
  );
}

// --- Relationships ---

export async function getNodeRelationships(
  nodeId: string,
  direction: "in" | "out" | "both" = "both"
): Promise<GraphRelationship[]> {
  return fetchJson<GraphRelationship[]>(
    `${BASE}/node/${encodeURIComponent(nodeId)}/relationships?direction=${direction}`
  );
}

// --- Path ---

export async function findPath(
  source: string,
  target: string,
  maxDepth = 8
): Promise<GraphPathResult> {
  const qs = new URLSearchParams({
    source,
    target,
    max_depth: String(maxDepth),
  });
  return fetchJson<GraphPathResult>(`${BASE}/path?${qs}`);
}

// --- Subgraph ---

export async function getSubgraph(
  center: string,
  depth = 2
): Promise<GraphSubgraph> {
  const qs = new URLSearchParams({ center, depth: String(depth) });
  return fetchJson<GraphSubgraph>(`${BASE}/subgraph?${qs}`);
}

// --- Search ---

export async function searchGraph(
  query: string,
  limit = 20
): Promise<SearchResult> {
  const qs = new URLSearchParams({ q: query, limit: String(limit) });
  return fetchJson<SearchResult>(`${BASE}/search?${qs}`);
}

// --- Analytics ---

export async function getOverview(): Promise<GraphAnalyticsOverview> {
  return fetchJson<GraphAnalyticsOverview>(`${BASE}/analytics/overview`);
}

export async function getInfluentialEvidence(
  limit = 20
): Promise<EvidenceInfluence[]> {
  return fetchJson<EvidenceInfluence[]>(
    `${BASE}/analytics/influential-evidence?limit=${limit}`
  );
}

export async function getDecisionPaths(
  limit = 10
): Promise<DecisionPathPattern[]> {
  return fetchJson<DecisionPathPattern[]>(
    `${BASE}/analytics/decision-paths?limit=${limit}`
  );
}

export async function getRejectionAnalysis(): Promise<RejectionAnalysis> {
  return fetchJson<RejectionAnalysis>(`${BASE}/analytics/rejection-causes`);
}

export async function getTemporalActivity(
  days = 30
): Promise<TemporalActivity> {
  return fetchJson<TemporalActivity>(`${BASE}/analytics/temporal?days=${days}`);
}

// --- Causal ---

export async function getCausalChain(
  nodeId: string,
  mode: "cause" | "impact" = "cause"
): Promise<CausalChain> {
  return fetchJson<CausalChain>(
    `${BASE}/causal/chain/${encodeURIComponent(nodeId)}?mode=${mode}`
  );
}

export async function explainDecision(
  decisionId: string
): Promise<DecisionExplanation> {
  return fetchJson<DecisionExplanation>(
    `${BASE}/causal/explain/${encodeURIComponent(decisionId)}`
  );
}

export async function getTradeLineage(
  positionId: string
): Promise<TradeLineage> {
  return fetchJson<TradeLineage>(
    `${BASE}/causal/lineage/${encodeURIComponent(positionId)}`
  );
}

// --- History ---

export async function getRelationshipHistory(
  relId: string,
  limit = 50
): Promise<GraphRelationshipHistory[]> {
  return fetchJson<GraphRelationshipHistory[]>(
    `${BASE}/history/relationship/${encodeURIComponent(relId)}?limit=${limit}`
  );
}

// --- Timeline ---

export async function getTimeline(days = 30): Promise<TemporalActivity> {
  return fetchJson<TemporalActivity>(`${BASE}/timeline?days=${days}`);
}
