"""Knowledge Graph REST API Endpoints (Phase 18).

All endpoints under /api/v1/graph/ providing graph node/relationship CRUD,
path finding, traversal, semantic search, analytics, causal analysis, and timeline.
"""

from __future__ import annotations

import logging
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Body, Depends, HTTPException, Query

from app.core.security import require_permissions
from app.knowledge_graph.service import (
    KnowledgeGraphService,
    get_knowledge_graph_service,
)
from app.shared.contracts.knowledge_graph import (
    CausalChain,
    DecisionExplanation,
    DecisionPathPattern,
    EvidenceInfluence,
    GraphAnalyticsOverview,
    GraphNode,
    GraphPathResult,
    GraphRelationship,
    GraphRelationshipHistory,
    GraphSubgraph,
    RejectionAnalysis,
    SearchResult,
    TemporalActivity,
    TradeLineage,
)

logger = logging.getLogger(__name__)
router = APIRouter()


# --- Helper to get service from lifespan ---


def _get_service() -> KnowledgeGraphService:
    return get_knowledge_graph_service()


# ============================================================
# Node Endpoints
# ============================================================


@router.get("/node/{node_id}", response_model=GraphNode)
async def get_node(
    node_id: str,
    service: KnowledgeGraphService = Depends(_get_service),
) -> GraphNode:
    """Get a single graph node by ID."""
    node = await service.get_node(node_id)
    if not node:
        raise HTTPException(status_code=404, detail=f"Node {node_id} not found")
    return node


@router.get("/nodes", response_model=list[GraphNode])
async def list_nodes(
    node_types: str | None = Query(None, description="Comma-separated node types"),
    domains: str | None = Query(None, description="Comma-separated domains"),
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    service: KnowledgeGraphService = Depends(_get_service),
) -> list[GraphNode]:
    """List/search graph nodes with optional type/domain filters."""
    node_type_list = node_types.split(",") if node_types else None
    domain_list = domains.split(",") if domains else None
    return await service.get_nodes(
        node_types=node_type_list,
        domains=domain_list,
        limit=limit,
        offset=offset,
    )


@router.post("/nodes", response_model=GraphNode, status_code=201)
async def create_node(
    node_type: str,
    label: str,
    domain: str,
    properties: dict[str, Any] = Body(default_factory=dict),
    service: KnowledgeGraphService = Depends(_get_service),
    _: object = Depends(require_permissions("write:knowledge_graph")),
) -> GraphNode:
    """Create a new graph node."""
    node_id = f"node_{uuid4().hex[:12]}"
    return await service.upsert_node(
        node_id=node_id,
        node_type=node_type,
        label=label,
        domain=domain,
        properties=properties,
    )


@router.get("/node/{node_id}/neighbors", response_model=GraphSubgraph)
async def get_node_neighbors(
    node_id: str,
    depth: int = Query(1, ge=1, le=5),
    direction: str = Query("both", pattern="^(in|out|both)$"),
    service: KnowledgeGraphService = Depends(_get_service),
) -> GraphSubgraph:
    """Get neighbors/traversal from a node."""
    return await service.traverse(
        start_ids=[node_id],
        direction=direction,
        max_depth=depth,
    )


# ============================================================
# Relationship Endpoints
# ============================================================


@router.post("/relationships", response_model=GraphRelationship, status_code=201)
async def create_relationship(
    source_node_id: str,
    target_node_id: str,
    relationship_type: str,
    weight: float = 1.0,
    properties: dict[str, Any] = Body(default_factory=dict),
    service: KnowledgeGraphService = Depends(_get_service),
    _: object = Depends(require_permissions("write:knowledge_graph")),
) -> GraphRelationship:
    """Create a relationship between two nodes."""
    # Validate both nodes exist
    source = await service.get_node(source_node_id)
    if not source:
        raise HTTPException(404, f"Source node {source_node_id} not found")
    target = await service.get_node(target_node_id)
    if not target:
        raise HTTPException(404, f"Target node {target_node_id} not found")

    return await service.create_relationship(
        source_id=source_node_id,
        target_id=target_node_id,
        rel_type=relationship_type,
        weight=weight,
        properties=properties,
    )


@router.get("/relationship/{rel_id}", response_model=GraphRelationship)
async def get_relationship(
    rel_id: str,
    service: KnowledgeGraphService = Depends(_get_service),
) -> GraphRelationship:
    """Get a single relationship by ID."""
    rel = await service.get_relationship(rel_id)
    if not rel:
        raise HTTPException(404, f"Relationship {rel_id} not found")
    return rel


@router.get(
    "/node/{node_id}/relationships",
    response_model=list[GraphRelationship],
)
async def get_node_relationships_endpoint(
    node_id: str,
    direction: str = Query("both", pattern="^(in|out|both)$"),
    rel_types: str | None = Query(None, description="Comma-separated relationship types"),
    service: KnowledgeGraphService = Depends(_get_service),
) -> list[GraphRelationship]:
    """Get all relationships for a node."""
    rel_type_list = rel_types.split(",") if rel_types else None
    return await service.get_node_relationships(
        node_id=node_id,
        direction=direction,
        rel_types=rel_type_list,
    )


# ============================================================
# Path Finding Endpoints
# ============================================================


@router.get("/path", response_model=GraphPathResult)
async def find_path(
    source: str = Query(..., description="Source node ID"),
    target: str = Query(..., description="Target node ID"),
    max_depth: int = Query(8, ge=1, le=15),
    rel_types: str | None = Query(None, description="Comma-separated relationship types"),
    service: KnowledgeGraphService = Depends(_get_service),
) -> GraphPathResult:
    """Find shortest path between two nodes."""
    rel_type_list = rel_types.split(",") if rel_types else None
    result = await service.find_path(
        source_id=source,
        target_id=target,
        max_depth=max_depth,
        rel_types=rel_type_list,
    )
    if not result:
        raise HTTPException(404, f"No path found between {source} and {target}")
    return result


# ============================================================
# Subgraph / Traversal Endpoints
# ============================================================


@router.get("/subgraph", response_model=GraphSubgraph)
async def get_subgraph(
    center: str = Query(..., description="Center node ID"),
    depth: int = Query(2, ge=1, le=5),
    node_types: str | None = Query(None, description="Comma-separated node types"),
    rel_types: str | None = Query(None, description="Comma-separated relationship types"),
    service: KnowledgeGraphService = Depends(_get_service),
) -> GraphSubgraph:
    """Extract subgraph around a center node."""
    node_type_list = node_types.split(",") if node_types else None
    rel_type_list = rel_types.split(",") if rel_types else None
    return await service.extract_subgraph(
        center_id=center,
        depth=depth,
        node_types=node_type_list,
        rel_types=rel_type_list,
    )


# ============================================================
# General Query Endpoint
# ============================================================


@router.post("/query", response_model=GraphSubgraph)
async def general_query(
    start_node_ids: list[str],
    max_depth: int = 4,
    direction: str = "both",
    rel_types: list[str] | None = None,
    service: KnowledgeGraphService = Depends(_get_service),
) -> GraphSubgraph:
    """General-purpose traversal query with flexible parameters."""
    return await service.traverse(
        start_ids=start_node_ids,
        direction=direction,
        rel_types=rel_types,
        max_depth=max_depth,
    )


# ============================================================
# Search Endpoints
# ============================================================


@router.post("/search", response_model=SearchResult)
async def search_nodes(
    query: str,
    node_types: list[str] | None = None,
    domains: list[str] | None = None,
    limit: int = 20,
    offset: int = 0,
    service: KnowledgeGraphService = Depends(_get_service),
) -> SearchResult:
    """Semantic/natural-language search across all graph nodes."""
    return await service.search(
        query=query,
        node_types=node_types,
        domains=domains,
        limit=limit,
        offset=offset,
    )


@router.get("/search", response_model=SearchResult)
async def search_nodes_get(
    q: str = Query(..., description="Search query text"),
    node_types: str | None = Query(None, description="Comma-separated node types"),
    domains: str | None = Query(None, description="Comma-separated domains"),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    service: KnowledgeGraphService = Depends(_get_service),
) -> SearchResult:
    """GET variant of semantic search."""
    if not isinstance(service, KnowledgeGraphService):
        service = _get_service()
    node_type_list = node_types.split(",") if node_types else None
    domain_list = domains.split(",") if domains else None
    return await service.search(
        query=q,
        node_types=node_type_list,
        domains=domain_list,
        limit=limit,
        offset=offset,
    )


# ============================================================
# Analytics Endpoints
# ============================================================


@router.get("/analytics/overview", response_model=GraphAnalyticsOverview)
async def analytics_overview(
    service: KnowledgeGraphService = Depends(_get_service),
) -> GraphAnalyticsOverview:
    """Graph statistics: total nodes, relationships, by type/domain."""
    if not isinstance(service, KnowledgeGraphService):
        service = _get_service()
    return await service.get_overview()


@router.get("/analytics/influential-evidence", response_model=list[EvidenceInfluence])
async def analytics_influential_evidence(
    limit: int = Query(20, ge=1, le=100),
    service: KnowledgeGraphService = Depends(_get_service),
) -> list[EvidenceInfluence]:
    """Most influential evidence types ranked by downstream connections."""
    return await service.get_influential_evidence(limit=limit)


@router.get("/analytics/decision-paths", response_model=list[DecisionPathPattern])
async def analytics_decision_paths(
    limit: int = Query(10, ge=1, le=50),
    service: KnowledgeGraphService = Depends(_get_service),
) -> list[DecisionPathPattern]:
    """Most common decision path patterns."""
    return await service.get_common_decision_paths(limit=limit)


@router.get("/analytics/rejection-causes", response_model=RejectionAnalysis)
async def analytics_rejection_causes(
    service: KnowledgeGraphService = Depends(_get_service),
) -> RejectionAnalysis:
    """Rejection cause analysis from risk/decision nodes."""
    return await service.get_rejection_analysis()


@router.get("/analytics/temporal", response_model=TemporalActivity)
async def analytics_temporal(
    days: int = Query(30, ge=1, le=365),
    service: KnowledgeGraphService = Depends(_get_service),
) -> TemporalActivity:
    """Time-series graph activity for timeline visualization."""
    return await service.get_temporal_activity(days=days)


# ============================================================
# Causal Analysis Endpoints
# ============================================================


@router.get("/causal/chain/{node_id}", response_model=CausalChain)
async def causal_chain(
    node_id: str,
    max_depth: int = Query(10, ge=1, le=20),
    mode: str = Query("cause", pattern="^(cause|impact)$"),
    service: KnowledgeGraphService = Depends(_get_service),
) -> CausalChain:
    """Get causal chain for a node. mode=cause traces backward (root causes),
    mode=impact traces forward (downstream effects)."""
    if not isinstance(service, KnowledgeGraphService):
        service = _get_service()
    if mode == "impact":
        return await service.trace_impact(node_id, max_depth)
    return await service.trace_cause(node_id, max_depth)


@router.get("/causal/explain/{decision_id}", response_model=DecisionExplanation)
async def explain_decision(
    decision_id: str,
    service: KnowledgeGraphService = Depends(_get_service),
) -> DecisionExplanation:
    """Full decision explanation: evidence, scenarios, context, risk."""
    try:
        return await service.explain_decision(decision_id)
    except ValueError as e:
        raise HTTPException(404, str(e)) from e


@router.get("/causal/lineage/{position_id}", response_model=TradeLineage)
async def trade_lineage(
    position_id: str,
    service: KnowledgeGraphService = Depends(_get_service),
) -> TradeLineage:
    """Full trade lineage from detection through to P&L."""
    try:
        return await service.trade_lineage(position_id)
    except ValueError as e:
        raise HTTPException(404, str(e)) from e


# ============================================================
# History Endpoints
# ============================================================


@router.get(
    "/history/relationship/{rel_id}",
    response_model=list[GraphRelationshipHistory],
)
async def relationship_history(
    rel_id: str,
    limit: int = Query(50, ge=1, le=200),
    service: KnowledgeGraphService = Depends(_get_service),
) -> list[GraphRelationshipHistory]:
    """Temporal history of a relationship's changes."""
    return await service.get_relationship_history(rel_id, limit=limit)


# ============================================================
# Timeline Endpoint (for UI)
# ============================================================


@router.get("/timeline", response_model=TemporalActivity)
async def timeline(
    days: int = Query(30, ge=1, le=365),
    service: KnowledgeGraphService = Depends(_get_service),
) -> TemporalActivity:
    """Timeline of graph activity for UI visualization."""
    return await service.get_temporal_activity(days=days)


# ============================================================
# Connected Components
# ============================================================


@router.get("/components", response_model=list[list[GraphNode]])
async def connected_components(
    service: KnowledgeGraphService = Depends(_get_service),
) -> list[list[GraphNode]]:
    """List all connected components in the graph."""
    return await service.connected_components()
