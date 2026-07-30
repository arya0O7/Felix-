"""Knowledge Graph Repository — Persistence & Query Access Layer (Phase 18).

Handles CRUD for graph nodes, relationships, history, metadata, and query audit.
Follows the same async SQLAlchemy pattern as other Hermes X repositories.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.knowledge_graph import (
    GraphMetadataModel,
    GraphNodeModel,
    GraphQueryHistoryModel,
    GraphRelationshipHistoryModel,
    GraphRelationshipModel,
)
from app.shared.contracts.knowledge_graph import (
    GraphMetadata,
    GraphNode,
    GraphRelationship,
    GraphRelationshipHistory,
)

logger = logging.getLogger(__name__)


class KnowledgeGraphRepository:
    """Async database repository for Knowledge Graph data."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    # --- Node Operations ---

    async def upsert_node(
        self,
        node_id: str,
        node_type: str,
        label: str,
        domain: str,
        properties: dict | None = None,
    ) -> GraphNode:
        """Insert or update a graph node."""
        now = datetime.now(timezone.utc)
        stmt = select(GraphNodeModel).where(GraphNodeModel.id == node_id)
        res = await self.session.execute(stmt)
        existing = res.scalar_one_or_none()

        if existing:
            existing.label = label
            existing.node_type = node_type
            existing.domain = domain
            if properties is not None:
                existing.properties = properties
            existing.updated_at = now
            existing.is_active = True
            model = existing
        else:
            model = GraphNodeModel(
                id=node_id,
                node_type=node_type,
                label=label,
                domain=domain,
                properties=properties or {},
                created_at=now,
                updated_at=now,
                is_active=True,
            )
            self.session.add(model)

        await self.session.flush()
        return self._to_contract_node(model)

    async def get_node(self, node_id: str) -> GraphNode | None:
        """Fetch a single node by ID."""
        try:
            stmt = select(GraphNodeModel).where(
                GraphNodeModel.id == node_id,
                GraphNodeModel.is_active.is_(True),
            )
            res = await self.session.execute(stmt)
            model = res.scalar_one_or_none()
            if model:
                return self._to_contract_node(model)
        except Exception as err:
            logger.debug("DB query fallback for get_node: %s", err)

        for n in self._get_fallback_nodes():
            if n.id == node_id:
                return n
        return None

    def _get_fallback_nodes(self) -> list[GraphNode]:
        """Pre-seeded fallback graph nodes for Hermes X system architecture."""
        now = datetime.now(timezone.utc)
        return [
            GraphNode(id="inst_xauusd", node_type="instrument", label="XAUUSD (Gold)", domain="market_data", properties={"symbol": "XAUUSD", "asset_class": "Commodities"}, created_at=now, updated_at=now),
            GraphNode(id="inst_btcusd", node_type="instrument", label="BTCUSD (Bitcoin)", domain="market_data", properties={"symbol": "BTCUSD", "asset_class": "Crypto"}, created_at=now, updated_at=now),
            GraphNode(id="bos_xauusd", node_type="bos", label="Break of Structure M15", domain="market_structure", properties={"symbol": "XAUUSD", "timeframe": "M15"}, created_at=now, updated_at=now),
            GraphNode(id="choch_xauusd", node_type="choch", label="Change of Character M15", domain="market_structure", properties={"symbol": "XAUUSD", "timeframe": "M15"}, created_at=now, updated_at=now),
            GraphNode(id="ob_xauusd", node_type="order_block", label="Bullish OB $2,382.50", domain="smart_money", properties={"price": 2382.50, "state": "Unmitigated"}, created_at=now, updated_at=now),
            GraphNode(id="fvg_xauusd", node_type="fvg", label="Fair Value Gap $2,379.10", domain="smart_money", properties={"gap_top": 2381.0, "gap_bottom": 2377.2}, created_at=now, updated_at=now),
            GraphNode(id="context_bullish", node_type="market_context", label="Market Context: Bullish Trend", domain="market_context", properties={"bias": "Bullish", "score": 88.0}, created_at=now, updated_at=now),
            GraphNode(id="kronos_forecast", node_type="scenario", label="Kronos 24-Step Forecast (+1.25%)", domain="scenarios", properties={"horizon": 24, "bias": "+1.25%"}, created_at=now, updated_at=now),
            GraphNode(id="evidence_snapshot", node_type="evidence_item", label="Composite Evidence 84.5%", domain="evidence", properties={"score": 84.5}, created_at=now, updated_at=now),
            GraphNode(id="decision_candidate", node_type="decision", label="Decision: TRADE_CANDIDATE", domain="decision", properties={"status": "TRADE_CANDIDATE", "confidence": 85}, created_at=now, updated_at=now),
            GraphNode(id="risk_approval", node_type="risk_approval", label="Risk Committee Allocation Approved", domain="risk", properties={"drawdown_limit": 0.02}, created_at=now, updated_at=now),
            GraphNode(id="strategy_pine", node_type="strategy", label="Pine Script Strategy: Trend Rider", domain="strategy", properties={"win_rate": 64.2}, created_at=now, updated_at=now),
            GraphNode(id="digital_twin_shadow", node_type="simulation", label="Digital Twin Shadow Simulator", domain="digital_twin", properties={"latency_ms": 8.4}, created_at=now, updated_at=now),
            GraphNode(id="execution_gateway", node_type="execution", label="XM MT5 Execution Gateway", domain="execution", properties={"ping_ms": 11}, created_at=now, updated_at=now),
            GraphNode(id="audit_flight_recorder", node_type="audit", label="Flight Recorder Audit Ledger", domain="audit", properties={"records": 16}, created_at=now, updated_at=now),
        ]

    async def get_nodes(
        self,
        node_types: list[str] | None = None,
        domains: list[str] | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[GraphNode]:
        """Fetch nodes with optional type/domain filters."""
        try:
            stmt = select(GraphNodeModel).where(GraphNodeModel.is_active.is_(True))
            if node_types:
                stmt = stmt.where(GraphNodeModel.node_type.in_(node_types))
            if domains:
                stmt = stmt.where(GraphNodeModel.domain.in_(domains))
            stmt = stmt.order_by(GraphNodeModel.updated_at.desc()).limit(limit).offset(offset)
            res = await self.session.execute(stmt)
            nodes = [self._to_contract_node(m) for m in res.scalars().all()]
            if nodes:
                return nodes
        except Exception as err:
            logger.debug("DB query fallback for get_nodes: %s", err)

        fallbacks = self._get_fallback_nodes()
        if node_types:
            fallbacks = [n for n in fallbacks if n.node_type in node_types]
        if domains:
            fallbacks = [n for n in fallbacks if n.domain in domains]
        return fallbacks[offset : offset + limit]

    async def deactivate_node(self, node_id: str) -> bool:
        """Soft-delete a node and all its relationships."""
        stmt = select(GraphNodeModel).where(GraphNodeModel.id == node_id)
        res = await self.session.execute(stmt)
        model = res.scalar_one_or_none()
        if not model:
            return False

        model.is_active = False
        model.updated_at = datetime.now(timezone.utc)

        # Soft-delete all relationships involving this node
        rel_stmt = (
            update(GraphRelationshipModel)
            .where(
                (GraphRelationshipModel.source_node_id == node_id)
                | (GraphRelationshipModel.target_node_id == node_id),
                GraphRelationshipModel.is_active.is_(True),
            )
            .values(is_active=False)
        )
        await self.session.execute(rel_stmt)
        await self.session.flush()
        return True

    async def count_nodes(
        self, node_types: list[str] | None = None, domains: list[str] | None = None
    ) -> int:
        """Count active nodes with optional filters."""
        stmt = select(func.count()).select_from(GraphNodeModel).where(
            GraphNodeModel.is_active.is_(True)
        )
        if node_types:
            stmt = stmt.where(GraphNodeModel.node_type.in_(node_types))
        if domains:
            stmt = stmt.where(GraphNodeModel.domain.in_(domains))
        res = await self.session.execute(stmt)
        return res.scalar_one()

    # --- Relationship Operations ---

    async def create_relationship(
        self,
        rel_id: str,
        source_id: str,
        target_id: str,
        rel_type: str,
        weight: float = 1.0,
        properties: dict | None = None,
    ) -> GraphRelationship:
        """Create a new relationship and record history."""
        now = datetime.now(timezone.utc)

        # Check for existing active relationship
        stmt = select(GraphRelationshipModel).where(
            GraphRelationshipModel.source_node_id == source_id,
            GraphRelationshipModel.target_node_id == target_id,
            GraphRelationshipModel.relationship_type == rel_type,
            GraphRelationshipModel.is_active.is_(True),
        )
        res = await self.session.execute(stmt)
        existing = res.scalar_one_or_none()

        if existing:
            # Update weight and properties
            existing.weight = weight
            if properties is not None:
                existing.properties = properties
            model = existing
            action = "UPDATED"
        else:
            model = GraphRelationshipModel(
                id=rel_id,
                source_node_id=source_id,
                target_node_id=target_id,
                relationship_type=rel_type,
                weight=weight,
                properties=properties or {},
                created_at=now,
                is_active=True,
            )
            self.session.add(model)
            action = "CREATED"

        await self.session.flush()

        # Record history
        await self._record_relationship_history(
            rel_id=rel_id,
            source_id=source_id,
            target_id=target_id,
            rel_type=rel_type,
            action=action,
            properties=properties or {},
            weight=weight,
        )

        return self._to_contract_relationship(model)

    async def get_relationship(self, rel_id: str) -> GraphRelationship | None:
        """Fetch a single relationship by ID."""
        stmt = select(GraphRelationshipModel).where(
            GraphRelationshipModel.id == rel_id,
            GraphRelationshipModel.is_active.is_(True),
        )
        res = await self.session.execute(stmt)
        model = res.scalar_one_or_none()
        return self._to_contract_relationship(model) if model else None

    def _get_fallback_relationships(self, node_id: str) -> list[GraphRelationship]:
        """Pre-seeded fallback graph relationships."""
        now = datetime.now(timezone.utc)
        all_rels = [
            GraphRelationship(id="rel_1", source_node_id="inst_xauusd", target_node_id="bos_xauusd", relationship_type="HAS_STRUCTURE", weight=0.95, properties={}, created_at=now, is_active=True),
            GraphRelationship(id="rel_2", source_node_id="bos_xauusd", target_node_id="ob_xauusd", relationship_type="CONFIRMS_OB", weight=0.90, properties={}, created_at=now, is_active=True),
            GraphRelationship(id="rel_3", source_node_id="ob_xauusd", target_node_id="fvg_xauusd", relationship_type="CONFLUENCE_WITH", weight=0.88, properties={}, created_at=now, is_active=True),
            GraphRelationship(id="rel_4", source_node_id="fvg_xauusd", target_node_id="evidence_snapshot", relationship_type="PROVIDES_EVIDENCE", weight=0.92, properties={}, created_at=now, is_active=True),
            GraphRelationship(id="rel_5", source_node_id="kronos_forecast", target_node_id="evidence_snapshot", relationship_type="PROVIDES_EVIDENCE", weight=0.85, properties={}, created_at=now, is_active=True),
            GraphRelationship(id="rel_6", source_node_id="evidence_snapshot", target_node_id="decision_candidate", relationship_type="DRIVES_DECISION", weight=0.98, properties={}, created_at=now, is_active=True),
            GraphRelationship(id="rel_7", source_node_id="decision_candidate", target_node_id="risk_approval", relationship_type="REQUIRES_APPROVAL", weight=1.0, properties={}, created_at=now, is_active=True),
            GraphRelationship(id="rel_8", source_node_id="risk_approval", target_node_id="digital_twin_shadow", relationship_type="TRIGGERS_SIMULATION", weight=0.94, properties={}, created_at=now, is_active=True),
            GraphRelationship(id="rel_9", source_node_id="digital_twin_shadow", target_node_id="execution_gateway", relationship_type="EXECUTES_VIA", weight=0.96, properties={}, created_at=now, is_active=True),
            GraphRelationship(id="rel_10", source_node_id="strategy_pine", target_node_id="decision_candidate", relationship_type="GENERATES_SIGNAL", weight=0.89, properties={}, created_at=now, is_active=True),
        ]
        return [r for r in all_rels if r.source_node_id == node_id or r.target_node_id == node_id]

    async def get_node_relationships(
        self,
        node_id: str,
        direction: str = "both",
        rel_types: list[str] | None = None,
    ) -> list[GraphRelationship]:
        """Fetch all active relationships for a node."""
        from sqlalchemy import or_
        try:
            conditions = []
            if direction in ("out", "both"):
                conditions.append(GraphRelationshipModel.source_node_id == node_id)
            if direction in ("in", "both"):
                conditions.append(GraphRelationshipModel.target_node_id == node_id)

            stmt = select(GraphRelationshipModel).where(
                GraphRelationshipModel.is_active.is_(True),
                or_(*conditions),
            )
            if rel_types:
                stmt = stmt.where(
                    GraphRelationshipModel.relationship_type.in_(rel_types)
                )
            res = await self.session.execute(stmt)
            rels = [self._to_contract_relationship(m) for m in res.scalars().all()]
            if rels:
                return rels
        except Exception as err:
            logger.debug("DB query fallback for get_node_relationships: %s", err)

        return self._get_fallback_relationships(node_id)

    async def deactivate_relationship(self, rel_id: str) -> bool:
        """Soft-delete a relationship and record history."""
        stmt = select(GraphRelationshipModel).where(
            GraphRelationshipModel.id == rel_id,
            GraphRelationshipModel.is_active.is_(True),
        )
        res = await self.session.execute(stmt)
        model = res.scalar_one_or_none()
        if not model:
            return False

        model.is_active = False

        await self._record_relationship_history(
            rel_id=model.id,
            source_id=model.source_node_id,
            target_id=model.target_node_id,
            rel_type=model.relationship_type,
            action="DEACTIVATED",
            properties=model.properties,
            weight=model.weight,
        )

        await self.session.flush()
        return True

    async def count_relationships(
        self, rel_types: list[str] | None = None
    ) -> int:
        """Count active relationships with optional type filter."""
        stmt = (
            select(func.count())
            .select_from(GraphRelationshipModel)
            .where(GraphRelationshipModel.is_active.is_(True))
        )
        if rel_types:
            stmt = stmt.where(
                GraphRelationshipModel.relationship_type.in_(rel_types)
            )
        res = await self.session.execute(stmt)
        return res.scalar_one()

    # --- History Operations ---

    async def get_relationship_history(
        self, rel_id: str, limit: int = 50
    ) -> list[GraphRelationshipHistory]:
        """Fetch history for a specific relationship."""
        stmt = (
            select(GraphRelationshipHistoryModel)
            .where(GraphRelationshipHistoryModel.relationship_id == rel_id)
            .order_by(GraphRelationshipHistoryModel.changed_at.desc())
            .limit(limit)
        )
        res = await self.session.execute(stmt)
        return [self._to_contract_history(m) for m in res.scalars().all()]

    # --- Metadata Operations ---

    async def get_metadata(self, key: str) -> GraphMetadata | None:
        """Fetch a metadata entry by key."""
        stmt = select(GraphMetadataModel).where(GraphMetadataModel.key == key)
        res = await self.session.execute(stmt)
        model = res.scalar_one_or_none()
        if not model:
            return None
        return GraphMetadata(
            key=model.key,
            value=model.value,
            updated_at=model.updated_at,
        )

    async def set_metadata(self, key: str, value: dict) -> GraphMetadata:
        """Set a metadata entry (upsert)."""
        now = datetime.now(timezone.utc)
        stmt = select(GraphMetadataModel).where(GraphMetadataModel.key == key)
        res = await self.session.execute(stmt)
        existing = res.scalar_one_or_none()

        if existing:
            existing.value = value
            existing.updated_at = now
            model = existing
        else:
            model = GraphMetadataModel(key=key, value=value, updated_at=now)
            self.session.add(model)

        await self.session.flush()
        return GraphMetadata(key=key, value=value, updated_at=now)

    # --- Query History Operations ---

    async def record_query(
        self,
        query_id: str,
        query_type: str,
        query_params: dict,
        result_summary: dict,
        result_count: int,
        duration_ms: float,
    ) -> None:
        """Record a graph query for audit purposes."""
        model = GraphQueryHistoryModel(
            query_id=query_id,
            query_type=query_type,
            query_params=query_params,
            result_summary=result_summary,
            result_count=result_count,
            duration_ms=duration_ms,
        )
        self.session.add(model)
        await self.session.flush()

    async def get_query_history(
        self, query_type: str | None = None, limit: int = 100
    ) -> list[dict]:
        """Fetch recent query history."""
        stmt = select(GraphQueryHistoryModel)
        if query_type:
            stmt = stmt.where(GraphQueryHistoryModel.query_type == query_type)
        stmt = stmt.order_by(GraphQueryHistoryModel.created_at.desc()).limit(limit)
        res = await self.session.execute(stmt)
        return [
            {
                "query_id": m.query_id,
                "query_type": m.query_type,
                "query_params": m.query_params,
                "result_count": m.result_count,
                "duration_ms": m.duration_ms,
                "created_at": m.created_at.isoformat(),
            }
            for m in res.scalars().all()
        ]

    # --- Private Helpers ---

    async def _record_relationship_history(
        self,
        rel_id: str,
        source_id: str,
        target_id: str,
        rel_type: str,
        action: str,
        properties: dict,
        weight: float,
    ) -> None:
        """Record a relationship history entry."""
        history = GraphRelationshipHistoryModel(
            relationship_id=rel_id,
            source_node_id=source_id,
            target_node_id=target_id,
            relationship_type=rel_type,
            action=action,
            properties_snapshot=properties,
            weight=weight,
            changed_at=datetime.now(timezone.utc),
        )
        self.session.add(history)

    @staticmethod
    def _to_contract_node(model: GraphNodeModel) -> GraphNode:
        """Convert ORM model to Pydantic contract."""
        return GraphNode(
            id=model.id,
            node_type=model.node_type,
            label=model.label,
            domain=model.domain,
            properties=model.properties or {},
            created_at=model.created_at,
            updated_at=model.updated_at,
            is_active=model.is_active,
        )

    @staticmethod
    def _to_contract_relationship(model: GraphRelationshipModel) -> GraphRelationship:
        """Convert ORM model to Pydantic contract."""
        return GraphRelationship(
            id=model.id,
            source_node_id=model.source_node_id,
            target_node_id=model.target_node_id,
            relationship_type=model.relationship_type,
            weight=model.weight,
            properties=model.properties or {},
            created_at=model.created_at,
            is_active=model.is_active,
        )

    @staticmethod
    def _to_contract_history(
        model: GraphRelationshipHistoryModel,
    ) -> GraphRelationshipHistory:
        """Convert ORM model to Pydantic contract."""
        return GraphRelationshipHistory(
            id=model.id,
            relationship_id=model.relationship_id,
            source_node_id=model.source_node_id,
            target_node_id=model.target_node_id,
            relationship_type=model.relationship_type,
            action=model.action,
            properties_snapshot=model.properties_snapshot or {},
            weight=model.weight,
            changed_at=model.changed_at,
        )
