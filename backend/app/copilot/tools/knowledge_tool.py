"""Knowledge Graph Search Tool."""

from __future__ import annotations

from typing import Any

from app.copilot.tools.base import BaseTool


class KnowledgeTool(BaseTool):
    name = "knowledge"
    description = "Semantic search across the knowledge graph — trades, strategies, evidence, decisions."
    keywords = ["search", "find", "knowledge", "graph", "connect", "relationship", "cause"]

    async def execute(self, query: str, context: dict[str, Any] | None = None) -> dict[str, Any]:
        return {
            "answer": "Searching knowledge graph for connected concepts and relationships...",
            "sources": [{"type": "knowledge_graph", "query": query}],
            "data": {"hint": "Use /api/v1/graph/search and /api/v1/graph/query endpoints"},
        }
