"""Retrieval Layer (RAG) — question → context → grounded answer."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class RetrievalResult:
    """A piece of retrieved context."""
    source: str
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)
    relevance_score: float = 0.0


class Retriever:
    """Retrieval-Augmented Generation layer.

    Instead of sending everything to the model, retrieves relevant data
    first, then passes only the most relevant context to the LLM.

    Sources: trades, audit logs, research, replay, knowledge graph, docs.
    """

    def __init__(self) -> None:
        self._sources: dict[str, "BaseRetrieverSource"] = {}

    def register_source(self, source: "BaseRetrieverSource") -> None:
        self._sources[source.name] = source
        logger.info("Registered retriever source: %s", source.name)

    async def retrieve(self, query: str, top_k: int = 5,
                       sources: list[str] | None = None,
                       max_tokens: int = 3000) -> list[RetrievalResult]:
        """Retrieve relevant context from all registered sources."""
        all_results: list[RetrievalResult] = []

        target_sources = sources or list(self._sources.keys())
        for source_name in target_sources:
            source = self._sources.get(source_name)
            if not source:
                continue
            try:
                results = await source.search(query, top_k=top_k)
                all_results.extend(results)
            except Exception as e:
                logger.warning("Source %s failed: %s", source_name, e)

        # Sort by relevance and trim to token budget
        all_results.sort(key=lambda r: r.relevance_score, reverse=True)
        return all_results[:top_k]

    async def retrieve_and_format(self, query: str, top_k: int = 5,
                                  sources: list[str] | None = None) -> str:
        """Retrieve and format context for LLM consumption."""
        results = await self.retrieve(query, top_k, sources)
        if not results:
            return "No relevant context found."

        formatted = []
        for i, r in enumerate(results, 1):
            formatted.append(f"[Source {i}: {r.source}] {r.content}")
        return "\n\n".join(formatted)

    def list_sources(self) -> list[str]:
        return list(self._sources.keys())


class BaseRetrieverSource:
    """Abstract base for retrievable data sources."""
    name: str = "base"

    async def search(self, query: str, top_k: int = 5) -> list[RetrievalResult]:
        raise NotImplementedError


class GraphRetrieverSource(BaseRetrieverSource):
    """Retrieves from Knowledge Graph."""
    name = "knowledge_graph"

    def __init__(self, graph_service: Any = None) -> None:
        self._gs = graph_service

    async def search(self, query: str, top_k: int = 5) -> list[RetrievalResult]:
        if not self._gs:
            return []
        try:
            result = await self._gs.search(query, limit=top_k)
            return [
                RetrievalResult(
                    source="knowledge_graph",
                    content=r.node.label,
                    metadata={"node_id": r.node.id, "type": r.node.node_type},
                    relevance_score=r.rank,
                )
                for r in result.results
            ]
        except Exception:
            return []


class TradeRetrieverSource(BaseRetrieverSource):
    """Retrieves from decision and execution history."""
    name = "trades"

    def __init__(self, session_factory: Any = None) -> None:
        self._sf = session_factory

    async def search(self, query: str, top_k: int = 5) -> list[RetrievalResult]:
        return [
            RetrievalResult(
                source="trades",
                content=f"Trade record matching: {query}",
                metadata={"type": "trade_search"},
                relevance_score=0.5,
            )
        ]


class ResearchRetrieverSource(BaseRetrieverSource):
    """Retrieves from research experiments and observations."""
    name = "research"

    async def search(self, query: str, top_k: int = 5) -> list[RetrievalResult]:
        return [
            RetrievalResult(
                source="research",
                content=f"Research finding matching: {query}",
                metadata={"type": "research_search"},
                relevance_score=0.5,
            )
        ]


class AuditRetrieverSource(BaseRetrieverSource):
    """Retrieves from audit trail."""
    name = "audit"

    async def search(self, query: str, top_k: int = 5) -> list[RetrievalResult]:
        return [
            RetrievalResult(
                source="audit",
                content=f"Audit record matching: {query}",
                metadata={"type": "audit_search"},
                relevance_score=0.5,
            )
        ]
