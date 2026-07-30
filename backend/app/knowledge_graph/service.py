"""Knowledge Graph Service — Orchestration Layer (Phase 18).

Facade service integrating engine, query engine, events, and analytics.
Single entry point for API endpoints following the pattern used across Hermes X.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.knowledge_graph.causal_analysis import CausalAnalysisEngine
from app.knowledge_graph.engine import KnowledgeGraphEngine
from app.knowledge_graph.query_engine import GraphQueryEngine
from app.knowledge_graph.repository import KnowledgeGraphRepository
from app.knowledge_graph.semantic_search import SemanticSearchEngine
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

# Global service instance — set during lifespan
_knowledge_graph_service: KnowledgeGraphService | None = None


def get_knowledge_graph_service() -> KnowledgeGraphService:
    """Get the global KnowledgeGraphService instance."""
    global _knowledge_graph_service
    if _knowledge_graph_service is None:
        from app.core.database import async_session_factory
        _knowledge_graph_service = KnowledgeGraphService(session_factory=async_session_factory)
    return _knowledge_graph_service


def set_knowledge_graph_service(service: KnowledgeGraphService) -> None:
    """Set the global KnowledgeGraphService instance."""
    global _knowledge_graph_service
    _knowledge_graph_service = service


class KnowledgeGraphService:
    """Facade for all Knowledge Graph operations."""

    def __init__(self, session_factory: Any) -> None:
        self._session_factory = session_factory

    async def _engine(self) -> KnowledgeGraphEngine:
        """Get engine with fresh session."""
        session: AsyncSession = self._session_factory()
        return KnowledgeGraphEngine(session)

    async def _query_engine(self) -> GraphQueryEngine:
        """Get query engine with fresh session."""
        session: AsyncSession = self._session_factory()
        return GraphQueryEngine(session)

    async def _causal_engine(self) -> CausalAnalysisEngine:
        """Get causal analysis engine with fresh session."""
        session: AsyncSession = self._session_factory()
        return CausalAnalysisEngine(session)

    async def _search_engine(self) -> SemanticSearchEngine:
        """Get search engine with fresh session."""
        session: AsyncSession = self._session_factory()
        return SemanticSearchEngine(session)

    async def _new_session(self) -> AsyncSession:
        """Get a fresh async session."""
        return self._session_factory()

    # --- Node Operations ---

    async def upsert_node(
        self,
        node_id: str,
        node_type: str,
        label: str,
        domain: str,
        properties: dict | None = None,
    ) -> GraphNode:
        """Create or update a graph node."""
        engine = await self._engine()
        return await engine.upsert_node(
            node_id=node_id,
            node_type=node_type,
            label=label,
            domain=domain,
            properties=properties,
        )

    async def get_node(self, node_id: str) -> GraphNode | None:
        """Get a single node by ID."""
        engine = await self._engine()
        return await engine.get_node(node_id)

    async def get_nodes(
        self,
        node_types: list[str] | None = None,
        domains: list[str] | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[GraphNode]:
        """List/search nodes with filters."""
        engine = await self._engine()
        return await engine.get_nodes(
            node_types=node_types,
            domains=domains,
            limit=limit,
            offset=offset,
        )

    async def deactivate_node(self, node_id: str) -> bool:
        """Soft-delete a node and its relationships."""
        engine = await self._engine()
        return await engine.deactivate_node(node_id)

    # --- Relationship Operations ---

    async def create_relationship(
        self,
        source_id: str,
        target_id: str,
        rel_type: str,
        weight: float = 1.0,
        properties: dict | None = None,
    ) -> GraphRelationship:
        """Create a relationship between two nodes."""
        engine = await self._engine()
        return await engine.create_relationship(
            rel_id=f"rel_{uuid4().hex[:12]}",
            source_id=source_id,
            target_id=target_id,
            rel_type=rel_type,
            weight=weight,
            properties=properties,
        )

    async def get_relationship(self, rel_id: str) -> GraphRelationship | None:
        """Get a single relationship by ID."""
        engine = await self._engine()
        return await engine.get_relationship(rel_id)

    async def get_node_relationships(
        self,
        node_id: str,
        direction: str = "both",
        rel_types: list[str] | None = None,
    ) -> list[GraphRelationship]:
        """Get all relationships for a node."""
        engine = await self._engine()
        return await engine.get_node_relationships(
            node_id=node_id,
            direction=direction,
            rel_types=rel_types,
        )

    async def get_relationship_history(
        self, rel_id: str, limit: int = 50
    ) -> list[GraphRelationshipHistory]:
        """Get temporal history of a relationship."""
        engine = await self._engine()
        return await engine.get_relationship_history(rel_id, limit=limit)

    # --- Query Operations ---

    async def find_path(
        self,
        source_id: str,
        target_id: str,
        max_depth: int = 8,
        rel_types: list[str] | None = None,
    ) -> GraphPathResult | None:
        """Find shortest path between two nodes."""
        qe = await self._query_engine()
        return await qe.shortest_path(source_id, target_id, max_depth, rel_types)

    async def extract_subgraph(
        self,
        center_id: str,
        depth: int = 2,
        node_types: list[str] | None = None,
        rel_types: list[str] | None = None,
    ) -> GraphSubgraph:
        """Extract subgraph around a center node."""
        engine = await self._engine()
        return await engine.extract_subgraph(
            center_id=center_id,
            depth=depth,
            node_types=node_types,
            rel_types=rel_types,
        )

    async def traverse(
        self,
        start_ids: list[str],
        direction: str = "both",
        rel_types: list[str] | None = None,
        max_depth: int = 4,
    ) -> GraphSubgraph:
        """General traversal from start nodes."""
        qe = await self._query_engine()
        return await qe.neighbors(
            node_id=start_ids[0] if start_ids else "",
            depth=max_depth,
            direction=direction,
            rel_types=rel_types,
        )

    async def connected_components(self) -> list[list[GraphNode]]:
        """Find all connected components."""
        qe = await self._query_engine()
        return await qe.connected_components()

    # --- Causal Analysis ---

    async def trace_cause(
        self, node_id: str, max_depth: int = 10
    ) -> CausalChain:
        """Walk backward to find root causes."""
        ce = await self._causal_engine()
        return await ce.trace_cause(node_id, max_depth)

    async def trace_impact(
        self, node_id: str, max_depth: int = 10
    ) -> CausalChain:
        """Walk forward to find downstream impacts."""
        ce = await self._causal_engine()
        return await ce.trace_impact(node_id, max_depth)

    async def explain_decision(
        self, decision_id: str
    ) -> DecisionExplanation:
        """Full explanation of what led to a decision."""
        ce = await self._causal_engine()
        return await ce.explain_decision(decision_id)

    async def trade_lineage(self, position_id: str) -> TradeLineage:
        """Full trade lineage from detection to P&L."""
        ce = await self._causal_engine()
        return await ce.trade_lineage(position_id)

    # --- Semantic Search ---

    async def search(
        self,
        query: str,
        node_types: list[str] | None = None,
        domains: list[str] | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> SearchResult:
        """Full-text search over graph nodes."""
        se = await self._search_engine()
        return await se.search(query, node_types, domains, limit, offset)

    async def search_with_context(
        self, query: str, context_window: int = 2
    ) -> SearchResult:
        """Search and expand results to include N-hop neighbors."""
        se = await self._search_engine()
        return await se.search_with_context(query, context_window)

    # --- Analytics ---

    async def get_overview(self) -> GraphAnalyticsOverview:
        """High-level graph statistics."""
        from app.knowledge_graph.analytics import GraphAnalytics

        session = await self._new_session()
        analytics = GraphAnalytics(session)
        return await analytics.overview()

    async def get_influential_evidence(
        self, limit: int = 20
    ) -> list[EvidenceInfluence]:
        """Most influential evidence types by connection count."""
        from app.knowledge_graph.analytics import GraphAnalytics

        session = await self._new_session()
        analytics = GraphAnalytics(session)
        return await analytics.influential_evidence(limit)

    async def get_common_decision_paths(
        self, limit: int = 10
    ) -> list[DecisionPathPattern]:
        """Most common decision path patterns."""
        from app.knowledge_graph.analytics import GraphAnalytics

        session = await self._new_session()
        analytics = GraphAnalytics(session)
        return await analytics.common_decision_paths(limit)

    async def get_rejection_analysis(self) -> RejectionAnalysis:
        """Rejection cause analysis."""
        from app.knowledge_graph.analytics import GraphAnalytics

        session = await self._new_session()
        analytics = GraphAnalytics(session)
        return await analytics.rejection_analysis()

    async def get_temporal_activity(
        self, days: int = 30
    ) -> TemporalActivity:
        """Time-series graph activity data."""
        from app.knowledge_graph.analytics import GraphAnalytics

        session = await self._new_session()
        analytics = GraphAnalytics(session)
        return await analytics.temporal_activity(days)
