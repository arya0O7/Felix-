"""Tests for Knowledge Graph API endpoints."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.knowledge_graph.service import set_knowledge_graph_service
from app.shared.contracts.knowledge_graph import (
    GraphNode,
    GraphRelationship,
    GraphSubgraph,
    SearchResult,
    SearchResultItem,
    GraphAnalyticsOverview,
    DecisionExplanation,
    TradeLineage,
)

NODE_NOW = "2024-01-01T00:00:00"


def _make_node(node_id: str = "test_node") -> GraphNode:
    return GraphNode(
        id=node_id, node_type="instrument", label="XAUUSD",
        domain="market_data", properties={},
        created_at=NODE_NOW, updated_at=NODE_NOW, is_active=True,
    )


@pytest.fixture(autouse=True)
def mock_service():
    """Mock the global knowledge graph service for all API tests."""
    svc = MagicMock()
    svc.get_node = AsyncMock(return_value=_make_node())
    svc.get_nodes = AsyncMock(return_value=[])
    svc.upsert_node = AsyncMock(return_value=_make_node("new_node"))
    svc.get_node_relationships = AsyncMock(return_value=[])
    svc.create_relationship = AsyncMock(return_value=MagicMock(
        id="rel_1", source_node_id="a", target_node_id="b",
        relationship_type="CONTAINS", weight=1.0, properties={},
        created_at=NODE_NOW, is_active=True,
    ))
    svc.find_path = AsyncMock(return_value=None)
    svc.extract_subgraph = AsyncMock(return_value=GraphSubgraph(
        nodes=[], relationships=[], center_node_id="center", depth=2,
    ))
    svc.traverse = AsyncMock(return_value=GraphSubgraph(
        nodes=[], relationships=[], center_node_id="start", depth=3,
    ))
    svc.search = AsyncMock(return_value=SearchResult(
        query="test", results=[], total_count=0, duration_ms=5.0,
    ))
    svc.get_overview = AsyncMock(return_value=GraphAnalyticsOverview(
        total_nodes=10, total_relationships=5,
        nodes_by_type={"instrument": 10}, nodes_by_domain={"market_data": 10},
        relationships_by_type={"CONTAINS": 5}, last_activity=None,
    ))
    svc.get_influential_evidence = AsyncMock(return_value=[])
    svc.get_common_decision_paths = AsyncMock(return_value=[])
    svc.get_rejection_analysis = AsyncMock(return_value=MagicMock(
        total_rejections=0, by_evaluator={}, by_policy={}, common_evidence_gaps=[],
    ))
    svc.get_temporal_activity = AsyncMock(return_value=MagicMock(
        dates=[], nodes_created=[], relationships_created=[],
    ))
    svc.trace_cause = AsyncMock(return_value=MagicMock(
        target_node_id="n1", chain=[], depth=0, confidence=1.0,
    ))
    svc.trace_impact = AsyncMock(return_value=MagicMock(
        target_node_id="n1", chain=[], depth=0, confidence=1.0,
    ))
    svc.explain_decision = AsyncMock(return_value=DecisionExplanation(
        decision_id="d1",
        decision_node=_make_node("d1"),
        evidence_chain=[],
        scenario_chain=[],
        market_context_chain=[],
        risk_chain=[],
        summary="test",
    ))
    svc.trade_lineage = AsyncMock(return_value=TradeLineage(
        position_id="p1",
        position_node=_make_node("p1"),
        chain=[],
        total_depth=0,
        outcome_summary=None,
    ))
    svc.get_relationship_history = AsyncMock(return_value=[])
    svc.connected_components = AsyncMock(return_value=[])
    set_knowledge_graph_service(svc)
    yield svc


class TestNodeEndpoints:
    async def test_get_node(self, client, mock_service):
        resp = await client.get("/api/v1/graph/node/test_node")
        assert resp.status_code == 200
        data = resp.json()
        assert data["id"] == "test_node"
        assert data["node_type"] == "instrument"

    async def test_get_node_not_found(self, client, mock_service):
        mock_service.get_node = AsyncMock(return_value=None)
        resp = await client.get("/api/v1/graph/node/missing")
        assert resp.status_code == 404

    async def test_list_nodes(self, client, mock_service):
        resp = await client.get("/api/v1/graph/nodes?limit=10")
        assert resp.status_code == 200


class TestRelationshipEndpoints:
    async def test_create_relationship(self, client, mock_service):
        mock_service.get_node = AsyncMock(return_value=MagicMock(id="a"))
        resp = await client.post(
            "/api/v1/graph/relationships",
            params={"source_node_id": "a", "target_node_id": "b", "relationship_type": "CONTAINS"},
        )
        assert resp.status_code == 201

    async def test_create_relationship_missing_source(self, client, mock_service):
        mock_service.get_node = AsyncMock(return_value=None)
        resp = await client.post(
            "/api/v1/graph/relationships",
            params={"source_node_id": "missing", "target_node_id": "b", "relationship_type": "CONTAINS"},
        )
        assert resp.status_code == 404


class TestPathEndpoint:
    async def test_path_not_found(self, client, mock_service):
        resp = await client.get("/api/v1/graph/path?source=a&target=b&max_depth=3")
        assert resp.status_code == 404

    async def test_path_found(self, client, mock_service):
        mock_service.find_path = AsyncMock(return_value=MagicMock(
            nodes=[], relationships=[], total_weight=1.0, depth=1,
        ))
        resp = await client.get("/api/v1/graph/path?source=a&target=b")
        assert resp.status_code == 200


class TestSearchEndpoint:
    async def test_search(self, client, mock_service):
        resp = await client.get("/api/v1/graph/search?q=gold+trade")
        assert resp.status_code == 200

    async def test_search_post(self, client, mock_service):
        resp = await client.post(
            "/api/v1/graph/search",
            params={"query": "rejected gold", "limit": 10},
        )
        assert resp.status_code == 200


class TestAnalyticsEndpoints:
    async def test_overview(self, client, mock_service):
        resp = await client.get("/api/v1/graph/analytics/overview")
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_nodes"] == 10

    async def test_influential_evidence(self, client, mock_service):
        resp = await client.get("/api/v1/graph/analytics/influential-evidence")
        assert resp.status_code == 200

    async def test_decision_paths(self, client, mock_service):
        resp = await client.get("/api/v1/graph/analytics/decision-paths")
        assert resp.status_code == 200

    async def test_rejection_causes(self, client, mock_service):
        resp = await client.get("/api/v1/graph/analytics/rejection-causes")
        assert resp.status_code == 200

    async def test_temporal(self, client, mock_service):
        resp = await client.get("/api/v1/graph/analytics/temporal?days=30")
        assert resp.status_code == 200


class TestCausalEndpoints:
    async def test_causal_chain(self, client, mock_service):
        resp = await client.get("/api/v1/graph/causal/chain/node1?mode=cause")
        assert resp.status_code == 200

    async def test_causal_impact(self, client, mock_service):
        resp = await client.get("/api/v1/graph/causal/chain/node1?mode=impact")
        assert resp.status_code == 200

    async def test_explain_decision(self, client, mock_service):
        resp = await client.get("/api/v1/graph/causal/explain/d1")
        assert resp.status_code == 200

    async def test_explain_decision_not_found(self, client, mock_service):
        mock_service.explain_decision = AsyncMock(side_effect=ValueError("not found"))
        resp = await client.get("/api/v1/graph/causal/explain/missing")
        assert resp.status_code == 404

    async def test_trade_lineage(self, client, mock_service):
        resp = await client.get("/api/v1/graph/causal/lineage/p1")
        assert resp.status_code == 200


class TestHistoryEndpoint:
    async def test_relationship_history(self, client, mock_service):
        resp = await client.get("/api/v1/graph/history/relationship/r1")
        assert resp.status_code == 200
