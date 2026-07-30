"""Tests for Knowledge Graph Repository.

Uses mock AsyncSession since no db_session fixture exists in project conftest.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.knowledge_graph.repository import KnowledgeGraphRepository
from app.models.knowledge_graph import (
    GraphNodeModel,
    GraphRelationshipModel,
    GraphRelationshipHistoryModel,
    GraphMetadataModel,
)


@pytest.fixture
def mock_session() -> AsyncMock:
    """Provide a mock async session."""
    session = AsyncMock(spec=AsyncSession)
    session.execute = AsyncMock()
    session.flush = AsyncMock()
    session.get = AsyncMock()
    session.add = MagicMock()
    return session


@pytest.fixture
def repo(mock_session: AsyncMock) -> KnowledgeGraphRepository:
    """Provide a repository with mock session."""
    return KnowledgeGraphRepository(mock_session)


class TestUpsertNode:
    async def test_creates_new_node(self, repo: KnowledgeGraphRepository, mock_session: AsyncMock):
        """Should create a new node when one doesn't exist."""
        mock_session.execute.return_value = MagicMock(scalar_one_or_none=lambda: None)

        node = await repo.upsert_node("new_node", "instrument", "XAUUSD", "market_data")

        assert node.id == "new_node"
        assert node.node_type == "instrument"
        assert node.label == "XAUUSD"
        assert node.domain == "market_data"
        assert node.is_active is True
        mock_session.add.assert_called_once()

    async def test_updates_existing_node(self, repo: KnowledgeGraphRepository, mock_session: AsyncMock):
        """Should update an existing node's label."""
        existing = MagicMock(spec=GraphNodeModel)
        existing.id = "existing_node"
        existing.label = "Old"
        existing.node_type = "instrument"
        existing.domain = "market_data"
        existing.properties = {}
        mock_session.execute.return_value = MagicMock(scalar_one_or_none=lambda: existing)

        node = await repo.upsert_node(
            "existing_node", "instrument", "New Label", "market_data",
            properties={"updated": True},
        )
        assert existing.label == "New Label"
        assert existing.properties["updated"] is True


class TestGetNode:
    async def test_returns_none_for_missing(self, repo: KnowledgeGraphRepository, mock_session: AsyncMock):
        mock_session.execute.return_value = MagicMock(scalar_one_or_none=lambda: None)
        node = await repo.get_node("nonexistent")
        assert node is None

    async def test_returns_node(self, repo: KnowledgeGraphRepository, mock_session: AsyncMock):
        model = MagicMock(spec=GraphNodeModel)
        model.id = "test_node"
        model.node_type = "scenario"
        model.label = "Test"
        model.domain = "scenarios"
        model.properties = {}
        model.created_at = MagicMock()
        model.updated_at = MagicMock()
        model.is_active = True
        mock_session.execute.return_value = MagicMock(scalar_one_or_none=lambda: model)

        node = await repo.get_node("test_node")
        assert node is not None
        assert node.label == "Test"


class TestRelationships:
    async def test_create_relationship(self, repo: KnowledgeGraphRepository, mock_session: AsyncMock):
        mock_session.execute.return_value = MagicMock(scalar_one_or_none=lambda: None)

        rel = await repo.create_relationship("rel_1", "node_a", "node_b", "CONTAINS", 0.9)

        assert rel.id == "rel_1"
        assert rel.relationship_type == "CONTAINS"
        assert rel.weight == 0.9
        assert rel.is_active is True
        assert mock_session.add.called

    async def test_deactivate_relationship(self, repo: KnowledgeGraphRepository, mock_session: AsyncMock):
        existing = MagicMock(spec=GraphRelationshipModel)
        existing.id = "rel_1"
        existing.is_active = True
        existing.source_node_id = "a"
        existing.target_node_id = "b"
        existing.relationship_type = "CONTAINS"
        existing.properties = {}
        existing.weight = 1.0
        mock_session.execute.return_value = MagicMock(scalar_one_or_none=lambda: existing)

        result = await repo.deactivate_relationship("rel_1")
        assert result is True
        assert existing.is_active is False

    async def test_get_node_relationships(self, repo: KnowledgeGraphRepository, mock_session: AsyncMock):
        rel = MagicMock(spec=GraphRelationshipModel)
        rel.id = "rel_1"
        rel.source_node_id = "a"
        rel.target_node_id = "b"
        rel.relationship_type = "CONTAINS"
        rel.weight = 1.0
        rel.properties = {}
        rel.created_at = MagicMock()
        rel.is_active = True
        mock_session.execute.return_value = MagicMock(scalars=lambda: MagicMock(all=lambda: [rel]))

        rels = await repo.get_node_relationships("a", direction="out")
        assert len(rels) == 1
        assert rels[0].id == "rel_1"


class TestMetadata:
    async def test_set_and_get(self, repo: KnowledgeGraphRepository, mock_session: AsyncMock):
        mock_session.execute.return_value = MagicMock(scalar_one_or_none=lambda: None)

        await repo.set_metadata("test_key", {"value": 42})

        existing = MagicMock(spec=GraphMetadataModel)
        existing.key = "test_key"
        existing.value = {"value": 42}
        existing.updated_at = MagicMock()
        mock_session.execute.return_value = MagicMock(scalar_one_or_none=lambda: existing)

        meta = await repo.get_metadata("test_key")
        assert meta is not None
        assert meta.value["value"] == 42


class TestCounts:
    async def test_count_nodes(self, repo: KnowledgeGraphRepository, mock_session: AsyncMock):
        mock_session.execute.return_value = MagicMock(scalar_one=lambda: 10)
        count = await repo.count_nodes()
        assert count == 10

    async def test_count_relationships(self, repo: KnowledgeGraphRepository, mock_session: AsyncMock):
        mock_session.execute.return_value = MagicMock(scalar_one=lambda: 5)
        count = await repo.count_relationships(rel_types=["CONTAINS"])
        assert count == 5


class TestQueryHistory:
    async def test_record_and_retrieve(self, repo: KnowledgeGraphRepository, mock_session: AsyncMock):
        await repo.record_query("q1", "search", {"q": "test"}, {"count": 5}, 5, 10.5)

        mock_session.execute.return_value = MagicMock(
            scalars=lambda: MagicMock(all=lambda: [
                MagicMock(
                    query_id="q1", query_type="search",
                    query_params={"q": "test"}, result_count=5,
                    duration_ms=10.5, created_at=MagicMock(isoformat=lambda: "2024-01-01T00:00:00"),
                )
            ])
        )
        history = await repo.get_query_history()
        assert len(history) >= 1
        assert history[0]["query_id"] == "q1"
