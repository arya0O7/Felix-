"""Tests for Knowledge Graph Engine."""

from __future__ import annotations

from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.knowledge_graph.engine import KnowledgeGraphEngine
from app.shared.contracts.knowledge_graph import (
    GraphNode,
    GraphRelationship,
    GraphSubgraph,
    GraphPathResult,
)


def make_node(node_id: str, node_type: str = "instrument", label: str = "Test",
              domain: str = "market_data") -> GraphNode:
    now = datetime.now(timezone.utc)
    return GraphNode(
        id=node_id, node_type=node_type, label=label, domain=domain,
        properties={}, created_at=now, updated_at=now, is_active=True,
    )


def make_rel(rel_id: str = "r1", source: str = "a", target: str = "b",
             rel_type: str = "CONTAINS") -> GraphRelationship:
    return GraphRelationship(
        id=rel_id, source_node_id=source, target_node_id=target,
        relationship_type=rel_type, weight=1.0, properties={},
        created_at=datetime.now(timezone.utc), is_active=True,
    )


@pytest.fixture
def mock_session() -> AsyncMock:
    return AsyncMock()


@pytest.fixture
def engine(mock_session: AsyncMock) -> KnowledgeGraphEngine:
    return KnowledgeGraphEngine(mock_session)


class TestNodeOperations:
    async def test_upsert_node(self, engine: KnowledgeGraphEngine):
        engine.repo.upsert_node = AsyncMock(return_value=make_node("n1"))
        node = await engine.upsert_node("n1", "instrument", "Test", "market_data")
        assert node.id == "n1"
        assert node.label == "Test"

    async def test_get_node(self, engine: KnowledgeGraphEngine):
        engine.repo.get_node = AsyncMock(return_value=make_node("n1"))
        node = await engine.get_node("n1")
        assert node.id == "n1"

    async def test_get_node_not_found(self, engine: KnowledgeGraphEngine):
        engine.repo.get_node = AsyncMock(return_value=None)
        node = await engine.get_node("nonexistent")
        assert node is None

    async def test_deactivate_node(self, engine: KnowledgeGraphEngine):
        engine.repo.deactivate_node = AsyncMock(return_value=True)
        result = await engine.deactivate_node("n1")
        assert result is True

    async def test_count_nodes(self, engine: KnowledgeGraphEngine):
        engine.repo.count_nodes = AsyncMock(return_value=5)
        count = await engine.count_nodes()
        assert count == 5


class TestRelationshipOperations:
    async def test_create_relationship(self, engine: KnowledgeGraphEngine):
        engine.repo.create_relationship = AsyncMock(return_value=make_rel("r1"))
        rel = await engine.create_relationship(
            source_id="a", target_id="b", rel_type="CONTAINS",
        )
        assert rel.id == "r1"

    async def test_get_node_relationships(self, engine: KnowledgeGraphEngine):
        engine.repo.get_node_relationships = AsyncMock(return_value=[make_rel("r1")])
        rels = await engine.get_node_relationships("n1", direction="both")
        assert len(rels) == 1

    async def test_get_relationship_history(self, engine: KnowledgeGraphEngine):
        engine.repo.get_relationship_history = AsyncMock(return_value=[MagicMock()])
        history = await engine.get_relationship_history("r1")
        assert len(history) == 1


class TestPathFinding:
    async def test_find_path(self, engine: KnowledgeGraphEngine):
        engine.repo.get_node = AsyncMock(return_value=make_node("a"))

        mock_row = MagicMock()
        mock_row._mapping = {
            "node_path": ["a", "b", "c"],
            "rel_path": ["r1", "r2"],
            "total_weight": 2.0,
            "depth": 2,
        }
        mock_res = MagicMock()
        mock_res.fetchone = lambda: mock_row
        engine._session.execute = AsyncMock(return_value=mock_res)
        engine.repo.get_node = AsyncMock(side_effect=[
            make_node("a"),   # source node lookup
            make_node("c"),   # target node lookup
            make_node("a"),   # path: a
            make_node("b"),   # path: b
            make_node("c"),   # path: c
        ])
        engine.repo.get_relationship = AsyncMock(side_effect=[
            make_rel("r1", "a", "b"),
            make_rel("r2", "b", "c"),
        ])

        result = await engine.find_path("a", "c", max_depth=5)
        assert result is not None
        assert result.depth == 2
        assert len(result.nodes) == 3
        assert len(result.relationships) == 2

    async def test_find_path_no_result(self, engine: KnowledgeGraphEngine):
        engine.repo.get_node = AsyncMock(return_value=make_node("a"))
        mock_res = MagicMock()
        mock_res.fetchone = lambda: None
        engine._session.execute = AsyncMock(return_value=mock_res)

        result = await engine.find_path("a", "nonexistent", max_depth=3)
        assert result is None

    async def test_find_path_missing_source(self, engine: KnowledgeGraphEngine):
        engine.repo.get_node = AsyncMock(return_value=None)
        result = await engine.find_path("missing", "b", max_depth=3)
        assert result is None


class TestSubgraphExtraction:
    async def test_extract_subgraph(self, engine: KnowledgeGraphEngine):
        engine.repo.get_node = AsyncMock(side_effect=[
            make_node("center"),
            make_node("neighbor"),
        ])
        engine.repo.get_node_relationships = AsyncMock(return_value=[make_rel(
            "r1", "center", "neighbor",
        )])
        engine.repo.get_relationship = AsyncMock(return_value=make_rel(
            "r1", "center", "neighbor",
        ))

        sub = await engine.extract_subgraph("center", depth=1)
        assert sub.center_node_id == "center"
        assert len(sub.nodes) >= 1
        assert len(sub.relationships) >= 1

    async def test_extract_subgraph_empty_result(self, engine: KnowledgeGraphEngine):
        engine.repo.get_node = AsyncMock(return_value=None)
        engine.repo.get_node_relationships = AsyncMock(return_value=[])

        sub = await engine.extract_subgraph("isolated", depth=2)
        assert sub.center_node_id == "isolated"
        assert len(sub.nodes) == 0


class TestTraversal:
    async def test_traverse(self, engine: KnowledgeGraphEngine):
        engine.repo.get_node_relationships = AsyncMock(return_value=[make_rel(
            "r1", "start", "neighbor",
        )])
        engine.repo.get_node = AsyncMock(side_effect=[
            make_node("start"),
            make_node("neighbor"),
        ])
        engine.repo.get_relationship = AsyncMock(return_value=make_rel(
            "r1", "start", "neighbor",
        ))

        sub = await engine.traverse(start_ids=["start"], max_depth=1)
        assert len(sub.nodes) >= 1

    async def test_traverse_no_relationships(self, engine: KnowledgeGraphEngine):
        engine.repo.get_node_relationships = AsyncMock(return_value=[])
        engine.repo.get_node = AsyncMock(return_value=make_node("lonely"))

        sub = await engine.traverse(start_ids=["lonely"], max_depth=3)
        assert len(sub.nodes) == 1
        assert len(sub.relationships) == 0
