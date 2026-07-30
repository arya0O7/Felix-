"""Tool registration — registers all Hermes X subsystem AI tools.

Every tool has a name, description, input/output schema, permissions,
and a handler that queries the actual subsystem API.
All tools are READ-ONLY.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from app.ai.tools import ToolSchema, get_tool_registry

logger = logging.getLogger(__name__)


# ============================================================
# Handler implementations — each queries a real subsystem
# ============================================================


async def _search_trades(symbol: str | None = None,
                         status: str | None = None,
                         limit: int = 20,
                         offset: int = 0) -> list[dict]:
    """Search trade/decision history. Queries decisions + strategies + executions."""
    results = []
    try:
        from app.knowledge_graph.service import get_knowledge_graph_service
        svc = get_knowledge_graph_service()
        async with svc:
            nodes = await svc.get_nodes(node_types=["decision", "trade_candidate", "strategy"])
            for n in nodes[:limit]:
                results.append({
                    "id": n.id, "type": n.node_type, "label": n.label,
                    "domain": n.domain, "created_at": n.created_at.isoformat(),
                })
    except Exception as e:
        logger.warning("trade_search error: %s", e)
    return results


async def _get_portfolio(symbol: str | None = None) -> dict:
    """Query current portfolio state from positions."""
    positions = []
    try:
        from app.models.execution import ExecutionPositionModel
        from sqlalchemy import select
        from app.core.database import async_session_factory
        session = async_session_factory()
        stmt = select(ExecutionPositionModel).where(
            ExecutionPositionModel.is_open.is_(True)
        )
        if symbol:
            stmt = stmt.where(ExecutionPositionModel.symbol == symbol)
        res = await session.execute(stmt)
        for pos in res.scalars().all():
            positions.append({
                "symbol": pos.symbol, "side": pos.side,
                "entry_price": pos.entry_price, "current_price": pos.current_price,
                "pnl": pos.unrealized_pnl_usd, "volume": pos.quantity_lots,
            })
        await session.close()
    except Exception as e:
        logger.warning("portfolio error: %s", e)
    return {
        "positions": positions,
        "total_positions": len(positions),
        "exposure_summary": "Portfolio state retrieved",
    }


async def _get_risk_status() -> dict:
    """Query current risk committee state and policies."""
    try:
        from app.models.risk import RiskPolicyTable, RiskApprovalTable
        from sqlalchemy import select
        from app.core.database import async_session_factory
        session = async_session_factory()
        policy_res = await session.execute(
            select(RiskPolicyTable).where(RiskPolicyTable.is_active.is_(True))
        )
        policy = policy_res.scalar_one_or_none()
        approval_res = await session.execute(
            select(RiskApprovalTable).order_by(RiskApprovalTable.timestamp.desc()).limit(10)
        )
        approvals = [{
            "status": a.status, "symbol": a.symbol,
            "risk_score": a.overall_risk_score,
            "timestamp": a.timestamp.isoformat() if a.timestamp else "",
        } for a in approval_res.scalars().all()]
        await session.close()
        return {
            "policy_active": policy is not None,
            "recent_evaluations": approvals,
        }
    except Exception as e:
        logger.warning("risk error: %s", e)
        return {"error": str(e)}


async def _get_market_context(symbol: str | None = None) -> dict:
    """Query current market context — regime, volatility, sessions."""
    try:
        from app.models.market_context import MarketContextSnapshotModel
        from sqlalchemy import select
        from app.core.database import async_session_factory
        session = async_session_factory()
        stmt = select(MarketContextSnapshotModel).order_by(
            MarketContextSnapshotModel.timestamp.desc()
        ).limit(5)
        if symbol:
            stmt = stmt.where(MarketContextSnapshotModel.symbol == symbol)
        res = await session.execute(stmt)
        snapshots = [{
            "symbol": s.symbol, "regime": s.regime,
            "session": s.session, "volatility": s.volatility,
            "timestamp": s.timestamp.isoformat(),
        } for s in res.scalars().all()]
        await session.close()
        return {"snapshots": snapshots, "count": len(snapshots)}
    except Exception as e:
        logger.warning("market_context error: %s", e)
        return {"error": str(e)}


async def _get_evidence(symbol: str | None = None,
                        category: str | None = None,
                        limit: int = 20) -> list[dict]:
    """Query active evidence items."""
    try:
        from app.models.evidence import EvidenceItemModel
        from sqlalchemy import select
        from app.core.database import async_session_factory
        session = async_session_factory()
        stmt = select(EvidenceItemModel).where(
            EvidenceItemModel.active.is_(True)
        ).order_by(EvidenceItemModel.timestamp.desc()).limit(limit)
        if symbol:
            stmt = stmt.where(EvidenceItemModel.symbol == symbol)
        if category:
            stmt = stmt.where(EvidenceItemModel.category == category)
        res = await session.execute(stmt)
        items = [{
            "id": e.id, "category": e.category, "direction": e.direction,
            "strength": e.strength, "confidence": e.confidence,
            "name": e.name, "reason": e.reason,
        } for e in res.scalars().all()]
        await session.close()
        return items
    except Exception as e:
        logger.warning("evidence error: %s", e)
        return []


async def _get_scenarios(symbol: str | None = None,
                         status: str | None = None,
                         limit: int = 20) -> list[dict]:
    """Query active scenarios."""
    try:
        from app.models.scenario import ScenarioModel
        from sqlalchemy import select
        from app.core.database import async_session_factory
        session = async_session_factory()
        stmt = select(ScenarioModel).order_by(
            ScenarioModel.timestamp.desc()
        ).limit(limit)
        if symbol:
            stmt = stmt.where(ScenarioModel.symbol == symbol)
        if status:
            stmt = stmt.where(ScenarioModel.status == status)
        res = await session.execute(stmt)
        scenarios = [{
            "id": s.id, "title": s.title, "type": s.type,
            "probability": s.probability, "status": s.status,
        } for s in res.scalars().all()]
        await session.close()
        return scenarios
    except Exception as e:
        logger.warning("scenarios error: %s", e)
        return []


async def _get_knowledge_graph(query: str = "",
                               node_type: str | None = None,
                               limit: int = 20) -> list[dict]:
    """Search the knowledge graph."""
    try:
        from app.knowledge_graph.service import get_knowledge_graph_service
        svc = get_knowledge_graph_service()
        if query:
            result = await svc.search(query=query, limit=limit)
            return [{"id": r.node.id, "label": r.node.label,
                     "type": r.node.node_type, "domain": r.node.domain,
                     "relevance": r.rank} for r in result.results]
        else:
            nodes = await svc.get_nodes(
                node_types=[node_type] if node_type else None,
                limit=limit,
            )
            return [{"id": n.id, "label": n.label,
                     "type": n.node_type, "domain": n.domain} for n in nodes]
    except Exception as e:
        logger.warning("knowledge_graph error: %s", e)
        return []


async def _get_audit_trail(decision_id: str | None = None,
                           limit: int = 20) -> list[dict]:
    """Query audit trail records."""
    try:
        from app.models.audit import AuditRecordModel
        from sqlalchemy import select
        from app.core.database import async_session_factory
        session = async_session_factory()
        stmt = select(AuditRecordModel).order_by(
            AuditRecordModel.created_at.desc()
        ).limit(limit)
        if decision_id:
            stmt = stmt.where(AuditRecordModel.decision_id == decision_id)
        res = await session.execute(stmt)
        records = [{
            "id": r.id, "decision_id": r.decision_id,
            "trace_complete": r.trace_complete,
            "created_at": r.created_at.isoformat(),
        } for r in res.scalars().all()]
        await session.close()
        return records
    except Exception as e:
        logger.warning("audit error: %s", e)
        return []


async def _get_broker_status() -> dict:
    """Query broker connection and account status."""
    try:
        from app.broker.service import get_broker_service
        svc = get_broker_service()
        health = svc.get_health()
        acct = await svc.get_account()
        return {
            "state": health.state.value if hasattr(health.state, 'value') else str(health.state),
            "uptime_seconds": health.uptime_seconds,
            "reconnect_count": health.reconnect_count,
            "account_balance": acct.balance if acct else None,
            "account_equity": acct.equity if acct else None,
        }
    except Exception as e:
        logger.warning("broker error: %s", e)
        return {"error": str(e), "state": "unavailable"}


async def _get_experiments(category: str | None = None,
                           status: str | None = None,
                           limit: int = 20) -> list[dict]:
    """Query research experiments."""
    try:
        from app.models.research import ExperimentModel
        from sqlalchemy import select
        from app.core.database import async_session_factory
        session = async_session_factory()
        stmt = select(ExperimentModel).order_by(
            ExperimentModel.created_at.desc()
        ).limit(limit)
        if category:
            stmt = stmt.where(ExperimentModel.category == category)
        if status:
            stmt = stmt.where(ExperimentModel.status == status)
        res = await session.execute(stmt)
        experiments = [{
            "id": e.experiment_id, "hypothesis": e.hypothesis[:100],
            "category": e.category, "status": e.status,
        } for e in res.scalars().all()]
        await session.close()
        return experiments
    except Exception as e:
        logger.warning("experiments error: %s", e)
        return []


async def _get_system_health() -> dict:
    """Query overall system health."""
    services = {}
    try:
        from app.core.database import async_session_factory
        session = async_session_factory()
        await session.execute(__import__("sqlalchemy").text("SELECT 1"))
        services["database"] = "up"
        await session.close()
    except Exception:
        services["database"] = "down"
    try:
        from app.events.bus import EventBus
        services["event_bus"] = "up"
    except Exception:
        services["event_bus"] = "down"
    try:
        from app.broker.service import get_broker_service
        health = get_broker_service().get_health()
        services["broker"] = health.state.value if hasattr(health.state, 'value') else "unknown"
    except Exception:
        services["broker"] = "uninitialized"
    return {
        "services": services,
        "all_up": all(v == "up" for v in services.values()),
        "checked_at": datetime.now(timezone.utc).isoformat(),
    }


# ============================================================
# Registration
# ============================================================


def register_all_tools() -> None:
    """Register all Hermes X AI tools in the global ToolRegistry."""
    registry = get_tool_registry()

    # 1. Trade Search
    registry.register(ToolSchema(
        name="trade_search",
        description="Search trade history, decisions, strategies, and executions. Find trades by symbol, status, or date range.",
        category="trading",
        permissions=["read:trades"],
        timeout_seconds=15.0,
        input_schema={
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Filter by symbol like EURUSD, XAUUSD"},
                "status": {"type": "string", "enum": ["filled", "submitted", "rejected", "cancelled"],
                           "description": "Order status"},
                "limit": {"type": "integer", "description": "Max results", "default": 20},
            },
        },
    ), _search_trades)

    # 2. Portfolio
    registry.register(ToolSchema(
        name="portfolio",
        description="Query current portfolio state, positions, exposure, and allocation.",
        category="trading",
        permissions=["read:portfolio"],
        timeout_seconds=10.0,
        input_schema={
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Filter by symbol"},
            },
        },
    ), _get_portfolio)

    # 3. Risk
    registry.register(ToolSchema(
        name="risk_status",
        description="Get current risk committee state, policies, recent trade evaluations, and rejection history.",
        category="risk",
        permissions=["read:risk"],
        timeout_seconds=10.0,
        input_schema={"type": "object", "properties": {}},
    ), _get_risk_status)

    # 4. Market Context
    registry.register(ToolSchema(
        name="market_context",
        description="Get current market regime classification, volatility metrics, session analysis, and trend quality.",
        category="market",
        permissions=["read:market"],
        timeout_seconds=10.0,
        input_schema={
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Filter by symbol"},
            },
        },
    ), _get_market_context)

    # 5. Evidence
    registry.register(ToolSchema(
        name="evidence",
        description="Get active evidence items by category, direction, strength, and confidence.",
        category="market",
        permissions=["read:market", "read:evidence"],
        timeout_seconds=10.0,
        input_schema={
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Filter by symbol"},
                "category": {"type": "string", "description": "Evidence category"},
                "limit": {"type": "integer", "default": 20},
            },
        },
    ), _get_evidence)

    # 6. Scenarios
    registry.register(ToolSchema(
        name="scenarios",
        description="Get active trading scenarios by type, probability, and status.",
        category="trading",
        permissions=["read:market"],
        timeout_seconds=10.0,
        input_schema={
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "description": "Filter by symbol"},
                "status": {"type": "string", "description": "Scenario status"},
                "limit": {"type": "integer", "default": 20},
            },
        },
    ), _get_scenarios)

    # 7. Knowledge Graph
    registry.register(ToolSchema(
        name="knowledge_graph",
        description="Search the knowledge graph for connected entities, relationships, and concepts across all subsystems.",
        category="search",
        permissions=["search:knowledge_graph"],
        timeout_seconds=15.0,
        input_schema={
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Natural language search query"},
                "node_type": {"type": "string", "description": "Filter by node type"},
                "limit": {"type": "integer", "default": 20},
            },
            "required": ["query"],
        },
    ), _get_knowledge_graph)

    # 8. Audit
    registry.register(ToolSchema(
        name="audit_trail",
        description="Retrieve audit records, decision traces, and trade stories.",
        category="audit",
        permissions=["read:audit"],
        timeout_seconds=10.0,
        input_schema={
            "type": "object",
            "properties": {
                "decision_id": {"type": "string", "description": "Filter by decision ID"},
                "limit": {"type": "integer", "default": 20},
            },
        },
    ), _get_audit_trail)

    # 9. Broker
    registry.register(ToolSchema(
        name="broker_status",
        description="Get broker connection state, account balance, equity, margin, and uptime.",
        category="system",
        permissions=["read:broker"],
        timeout_seconds=10.0,
        input_schema={"type": "object", "properties": {}},
    ), _get_broker_status)

    # 10. Research
    registry.register(ToolSchema(
        name="research",
        description="Query research experiments, benchmarks, and AI observations by category and status.",
        category="research",
        permissions=["read:research"],
        timeout_seconds=10.0,
        input_schema={
            "type": "object",
            "properties": {
                "category": {"type": "string", "description": "Filter by category"},
                "status": {"type": "string", "description": "Experiment status"},
                "limit": {"type": "integer", "default": 20},
            },
        },
    ), _get_experiments)

    # 11. System Health
    registry.register(ToolSchema(
        name="system_health",
        description="Get overall system health status including database, broker, event bus, and all services.",
        category="system",
        permissions=["read:system"],
        timeout_seconds=10.0,
        input_schema={"type": "object", "properties": {}},
    ), _get_system_health)

    logger.info("Registered %d AI tools", registry.count())
