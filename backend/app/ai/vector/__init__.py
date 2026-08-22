"""Vector Store — pluggable interface for embedding storage and similarity search.

Supports future integrations (Pinecone, Weaviate, Qdrant, pgvector) without
changing business logic.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class VectorRecord:
    """A stored vector with metadata."""
    id: str
    vector: list[float]
    metadata: dict[str, Any] = field(default_factory=dict)
    text: str = ""
    namespace: str = "default"


@dataclass
class VectorSearchResult:
    """Result of a similarity search."""
    id: str
    score: float
    metadata: dict[str, Any] = field(default_factory=dict)
    text: str = ""


class BaseVectorStore(ABC):
    """Abstract interface for vector storage backends."""

    @abstractmethod
    async def upsert(self, records: list[VectorRecord]) -> int:
        ...

    @abstractmethod
    async def search(self, vector: list[float], top_k: int = 10,
                     namespace: str | None = None) -> list[VectorSearchResult]:
        ...

    @abstractmethod
    async def delete(self, ids: list[str]) -> bool:
        ...

    @abstractmethod
    async def health(self) -> bool:
        ...


class InMemoryVectorStore(BaseVectorStore):
    """In-memory vector store for development/test. Uses cosine similarity."""

    def __init__(self) -> None:
        self._records: dict[str, VectorRecord] = {}

    async def upsert(self, records: list[VectorRecord]) -> int:
        count = 0
        for rec in records:
            self._records[rec.id] = rec
            count += 1
        return count

    async def search(self, vector: list[float], top_k: int = 10,
                     namespace: str | None = None) -> list[VectorSearchResult]:
        scored = []
        for rec in self._records.values():
            if namespace and rec.namespace != namespace:
                continue
            sim = self._cosine_similarity(vector, rec.vector)
            scored.append(VectorSearchResult(
                id=rec.id, score=sim, metadata=rec.metadata, text=rec.text,
            ))
        scored.sort(key=lambda x: x.score, reverse=True)
        return scored[:top_k]

    async def delete(self, ids: list[str]) -> bool:
        for rid in ids:
            self._records.pop(rid, None)
        return True

    async def health(self) -> bool:
        return True

    @staticmethod
    def _cosine_similarity(a: list[float], b: list[float]) -> float:
        dot = sum(x * y for x, y in zip(a, b, strict=False))
        na = sum(x * x for x in a) ** 0.5
        nb = sum(y * y for y in b) ** 0.5
        return dot / (na * nb) if na * nb > 0 else 0.0

    def count(self) -> int:
        return len(self._records)


_store: BaseVectorStore | None = None


def get_vector_store() -> BaseVectorStore:
    global _store
    if _store is None:
        _store = InMemoryVectorStore()
    return _store
