/* TypeScript interfaces matching Knowledge Graph Pydantic contracts (Phase 18). */

export interface GraphNode {
  id: string;
  node_type: string;
  label: string;
  domain: string;
  properties: Record<string, unknown>;
  created_at: string;
  updated_at: string;
  is_active: boolean;
}

export interface GraphRelationship {
  id: string;
  source_node_id: string;
  target_node_id: string;
  relationship_type: string;
  weight: number;
  properties: Record<string, unknown>;
  created_at: string;
  is_active: boolean;
}

export interface GraphRelationshipHistory {
  id: number;
  relationship_id: string;
  source_node_id: string;
  target_node_id: string;
  relationship_type: string;
  action: string;
  properties_snapshot: Record<string, unknown>;
  weight: number;
  changed_at: string;
}

export interface GraphPathResult {
  nodes: GraphNode[];
  relationships: GraphRelationship[];
  total_weight: number;
  depth: number;
}

export interface GraphSubgraph {
  nodes: GraphNode[];
  relationships: GraphRelationship[];
  center_node_id: string;
  depth: number;
}

export interface SearchResult {
  query: string;
  results: SearchResultItem[];
  total_count: number;
  duration_ms: number;
}

export interface SearchResultItem {
  node: GraphNode;
  rank: number;
  highlight: string;
  context_nodes?: GraphNode[];
}

export interface GraphAnalyticsOverview {
  total_nodes: number;
  total_relationships: number;
  nodes_by_type: Record<string, number>;
  nodes_by_domain: Record<string, number>;
  relationships_by_type: Record<string, number>;
  last_activity: string | null;
}

export interface EvidenceInfluence {
  node: GraphNode;
  downstream_connections: number;
  scenarios_supported: number;
  decisions_informed: number;
  strategies_validated: number;
}

export interface DecisionPathPattern {
  path_types: string[];
  frequency: number;
  avg_weight: number;
  success_rate?: number;
}

export interface RejectionAnalysis {
  total_rejections: number;
  by_evaluator: Record<string, number>;
  by_policy: Record<string, number>;
  common_evidence_gaps: string[];
}

export interface TemporalActivity {
  dates: string[];
  nodes_created: number[];
  relationships_created: number[];
}

export interface CausalChain {
  target_node_id: string;
  chain: CausalStep[];
  depth: number;
  confidence: number;
}

export interface CausalStep {
  node: GraphNode;
  relationship: GraphRelationship;
  causality_type: string;
  weight: number;
}

export interface DecisionExplanation {
  decision_id: string;
  decision_node: GraphNode;
  evidence_chain: CausalStep[];
  scenario_chain: CausalStep[];
  market_context_chain: CausalStep[];
  risk_chain: CausalStep[];
  summary: string;
}

export interface TradeLineage {
  position_id: string;
  position_node: GraphNode;
  chain: CausalStep[];
  total_depth: number;
  outcome_summary?: string;
}
