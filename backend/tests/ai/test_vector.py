"""Tests for Vector Store interface."""

import pytest

from app.ai.vector import InMemoryVectorStore, VectorRecord


@pytest.fixture
def store():
    return InMemoryVectorStore()


class TestInMemoryVectorStore:
    async def test_upsert_and_search(self, store):
        await store.upsert([
            VectorRecord(id="v1", vector=[1.0, 0.0, 0.0], text="market data", namespace="test"),
            VectorRecord(id="v2", vector=[0.0, 1.0, 0.0], text="risk data", namespace="test"),
        ])
        results = await store.search([1.0, 0.1, 0.0], top_k=2, namespace="test")
        assert len(results) == 2
        assert results[0].id == "v1"
        assert results[0].score > 0.9

    async def test_search_empty(self, store):
        results = await store.search([1.0, 0.0, 0.0])
        assert len(results) == 0

    async def test_delete(self, store):
        await store.upsert([VectorRecord(id="v1", vector=[1.0, 0.0, 0.0])])
        await store.delete(["v1"])
        results = await store.search([1.0, 0.0, 0.0])
        assert len(results) == 0

    async def test_namespace_isolation(self, store):
        await store.upsert([
            VectorRecord(id="v1", vector=[1.0, 0.0, 0.0], namespace="a"),
            VectorRecord(id="v2", vector=[1.0, 0.0, 0.0], namespace="b"),
        ])
        results = await store.search([1.0, 0.0, 0.0], namespace="a")
        assert len(results) == 1
        assert results[0].id == "v1"

    async def test_health(self, store):
        assert await store.health() is True

    async def test_cosine_similarity_identical(self, store):
        sim = store._cosine_similarity([1.0, 0.0, 0.0], [1.0, 0.0, 0.0])
        assert abs(sim - 1.0) < 0.001

    async def test_cosine_similarity_orthogonal(self, store):
        sim = store._cosine_similarity([1.0, 0.0], [0.0, 1.0])
        assert abs(sim) < 0.001

    async def test_count(self, store):
        await store.upsert([VectorRecord(id="v1", vector=[1.0, 0.0])])
        assert store.count() == 1
