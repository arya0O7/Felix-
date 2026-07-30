"""Knowledge Graph Pydantic Contracts (Phase 18).

Shared dataclasses for graph nodes, relationships, queries, analytics,
causal analysis, and semantic search. Import from here for cross-module types.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


# --- Node & Relationship Contracts ---


class GraphNode(BaseModel):
    """Contract for a graph node."""

    model_config = ConfigDict(frozen=True)

    id: str
    node_type: str
    label: str
    domain: str
    properties: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime
    is_active: bool = True


class GraphRelationship(BaseModel):
    """Contract for a graph relationship."""

    model_config = ConfigDict(frozen=True)

    id: str
    source_node_id: str
    target_node_id: str
    relationship_type: str
    weight: float = 1.0
    properties: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
    is_active: bool = True


class GraphRelationshipHistory(BaseModel):
    """Contract for a relationship history entry."""

    model_config = ConfigDict(frozen=True)

    id: int
    relationship_id: str
    source_node_id: str
    target_node_id: str
    relationship_type: str
    action: str  # CREATED, UPDATED, DEACTIVATED
    properties_snapshot: dict[str, Any] = Field(default_factory=dict)
    weight: float = 1.0
    changed_at: datetime


# --- Query Contracts ---


class GraphPathResult(BaseModel):
    """Result of a path-finding query between two nodes."""

    model_config = ConfigDict(frozen=True)

    nodes: list[GraphNode]
    relationships: list[GraphRelationship]
    total_weight: float
    depth: int


class GraphSubgraph(BaseModel):
    """A subgraph extracted around a center node."""

    model_config = ConfigDict(frozen=True)

    nodes: list[GraphNode]
    relationships: list[GraphRelationship]
    center_node_id: str
    depth: int


class GraphQueryRequest(BaseModel):
    """Flexible graph query request."""

    model_config = ConfigDict(frozen=True)

    query_type: str  # 'traversal', 'path', 'subgraph'
    start_node_ids: list[str]
    max_depth: int = 4
    node_types: list[str] | None = None
    relationship_types: list[str] | None = None
    filters: dict[str, Any] = Field(default_factory=dict)


class GraphSearchRequest(BaseModel):
    """Semantic/text search request."""

    model_config = ConfigDict(frozen=True)

    query: str
    node_types: list[str] | None = None
    domains: list[str] | None = None
    limit: int = 20
    offset: int = 0


# --- Causal Analysis Contracts ---


class CausalStep(BaseModel):
    """One step in a causal chain."""

    model_config = ConfigDict(frozen=True)

    node: GraphNode
    relationship: GraphRelationship
    causality_type: str  # 'direct', 'contributing', 'contextual'
    weight: float


class CausalChain(BaseModel):
    """Full causal chain leading to or from a node."""

    model_config = ConfigDict(frozen=True)

    target_node_id: str
    chain: list[CausalStep]
    depth: int
    confidence: float


class DecisionExplanation(BaseModel):
    """Full explanation of what led to a decision."""

    model_config = ConfigDict(frozen=True)

    decision_id: str
    decision_node: GraphNode
    evidence_chain: list[CausalStep]
    scenario_chain: list[CausalStep]
    market_context_chain: list[CausalStep]
    risk_chain: list[CausalStep]
    summary: str


class TradeLineage(BaseModel):
    """Full lineage of a trade from detection to P&L."""

    model_config = ConfigDict(frozen=True)

    position_id: str
    position_node: GraphNode
    chain: list[CausalStep]
    total_depth: int
    outcome_summary: str | None = None


# --- Analytics Contracts ---


class GraphAnalyticsOverview(BaseModel):
    """High-level graph statistics."""

    model_config = ConfigDict(frozen=True)

    total_nodes: int
    total_relationships: int
    nodes_by_type: dict[str, int]
    nodes_by_domain: dict[str, int]
    relationships_by_type: dict[str, int]
    last_activity: datetime | None = None


class EvidenceInfluence(BaseModel):
    """Evidence node ranked by influence."""

    model_config = ConfigDict(frozen=True)

    node: GraphNode
    downstream_connections: int
    scenarios_supported: int
    decisions_informed: int
    strategies_validated: int


class DecisionPathPattern(BaseModel):
    """Common decision path pattern."""

    model_config = ConfigDict(frozen=True)

    path_types: list[str]
    frequency: int
    avg_weight: float
    success_rate: float | None = None


class RejectionAnalysis(BaseModel):
    """Analysis of rejected decisions."""

    model_config = ConfigDict(frozen=True)

    total_rejections: int
    by_evaluator: dict[str, int]
    by_policy: dict[str, int]
    common_evidence_gaps: list[str]


class TemporalActivity(BaseModel):
    """Time-series graph activity."""

    model_config = ConfigDict(frozen=True)

    dates: list[str]
    nodes_created: list[int]
    relationships_created: list[int]


class DomainCoverage(BaseModel):
    """Domain coverage analysis — which domains are well-represented."""

    model_config = ConfigDict(frozen=True)

    nodes_by_domain: dict[str, int]
    cross_domain_relationships: dict[str, int]
    domain_gaps: list[str]


# --- Search Contracts ---


class SearchResult(BaseModel):
    """Semantic search results."""

    model_config = ConfigDict(frozen=True)

    query: str
    results: list[SearchResultItem]
    total_count: int
    duration_ms: float


class SearchResultItem(BaseModel):
    """One search result with relevance scoring."""

    model_config = ConfigDict(frozen=True)

    node: GraphNode
    rank: float
    highlight: str
    context_nodes: list[GraphNode] | None = None


# --- Metadata Contracts ---


class GraphMetadata(BaseModel):
    """Graph metadata entry."""

    model_config = ConfigDict(frozen=True)

    key: str
    value: dict[str, Any]
    updated_at: datetime
