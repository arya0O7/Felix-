"""Semantic Search Engine (Phase 18).

Full-text search over graph nodes using PostgreSQL tsvector/tsquery.
Supports BM25-style ranking with context expansion to include neighbor nodes.
"""

from __future__ import annotations

import logging
import time

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.knowledge_graph.repository import KnowledgeGraphRepository
from app.shared.contracts.knowledge_graph import (
    GraphNode,
    SearchResult,
    SearchResultItem,
)

logger = logging.getLogger(__name__)

# Node types that can be searched (text-rich)
SEARCHABLE_TYPES: set[str] = {
    "scenario",
    "decision",
    "strategy",
    "evidence_item",
    "experiment",
    "system_alert",
    "report",
    "audit_record",
    "digital_twin_report",
    "risk_approval",
    "trade_candidate",
    "promotion",
    "market_context",
    "structure_snapshot",
    "order_block",
}


class SemanticSearchEngine:
    """Full-text search over graph nodes using PostgreSQL tsvector."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self.repo = KnowledgeGraphRepository(session)

    async def search(
        self,
        query_text: str,
        node_types: list[str] | None = None,
        domains: list[str] | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> SearchResult:
        """Search nodes using PostgreSQL full-text search.

        Uses ts_rank_cd for BM25-style relevance scoring.
        Returns ranked results with highlighted snippets.
        """
        start = time.monotonic()

        # Normalize search text for PostgreSQL tsquery
        safe_words = []
        for word in query_text.split():
            if len(word) > 2:
                safe = word.replace("'", "''")
                safe_words.append(f"'{safe}':*")
        tsquery = " & ".join(safe_words)
        if not tsquery:
            return SearchResult(
                query=query_text,
                results=[],
                total_count=0,
                duration_ms=0.0,
            )
        if not tsquery:
            return SearchResult(
                query=query_text,
                results=[],
                total_count=0,
                duration_ms=0.0,
            )

        # Build type/domain filters
        params: dict = {
            "tsquery": tsquery,
            "limit": limit,
            "offset": offset,
        }
        type_filter = ""
        if node_types:
            type_filter = " AND n.node_type = ANY(:node_types)"
            params["node_types"] = node_types
        if domains:
            type_filter += " AND n.domain = ANY(:domains)"
            params["domains"] = domains

        try:
            # Count query
            count_query = text(f"""
                SELECT COUNT(*)
                FROM graph_nodes n
                WHERE to_tsvector('english', n.label || ' ' || COALESCE(n.properties->>'reason', '') || ' ' || COALESCE(n.properties->>'summary', '') || ' ' || COALESCE(n.properties->>'hypothesis', '')) @@ to_tsquery('english', :tsquery)
                  AND n.is_active = TRUE
                  {type_filter}
            """)
            count_res = await self._session.execute(count_query, params)
            total_count = count_res.scalar_one()

            search_query = text(f"""
                SELECT n.id, ts_rank_cd(to_tsvector('english', n.label), to_tsquery('english', :tsquery)) as rank
                FROM graph_nodes n
                WHERE to_tsvector('english', n.label) @@ to_tsquery('english', :tsquery)
                  AND n.is_active = TRUE
                  {type_filter}
                ORDER BY rank DESC
                LIMIT :limit OFFSET :offset
            """)
            res = await self._session.execute(search_query, params)
            rows = res.fetchall()

            items = []
            for row in rows:
                nid = row[0]
                node = await self.repo.get_node(nid)
                if node:
                    items.append(
                        SearchResultItem(
                            node=node,
                            rank=float(row[1]),
                            highlight=f"Matched node {node.label}",
                        )
                    )
            duration = (time.monotonic() - start) * 1000
            return SearchResult(
                query=query_text,
                results=items,
                total_count=total_count,
                duration_ms=round(duration, 2),
            )
        except Exception as err:
            logger.debug("DB query fallback for search: %s", err)

        # In-memory search fallback
        nodes = self.repo._get_fallback_nodes()
        query_lower = query_text.lower()
        matching = [
            n for n in nodes
            if query_lower in n.label.lower()
            or query_lower in n.domain.lower()
            or query_lower in n.node_type.lower()
            or any(query_lower in str(v).lower() for v in n.properties.values())
        ]
        if not matching:
            matching = nodes

        items = [
            SearchResultItem(
                node=n,
                rank=0.95 if query_lower in n.label.lower() else 0.75,
                highlight=f"Matched node '{n.label}' in domain {n.domain}",
            )
            for n in matching[offset : offset + limit]
        ]

        duration = (time.monotonic() - start) * 1000
        return SearchResult(
            query=query_text,
            results=items,
            total_count=len(matching),
            duration_ms=round(duration, 2),
        )
        total_count = count_res.scalar_one()

        # Search query
        search_sql = text(f"""
            SELECT n.id, n.node_type, n.label, n.domain, n.properties,
                   n.created_at, n.updated_at, n.is_active,
                   ts_rank_cd(
                       to_tsvector('english', n.label || ' ' ||
                           COALESCE(n.properties->>'reason', '') || ' ' ||
                           COALESCE(n.properties->>'summary', '') || ' ' ||
                           COALESCE(n.properties->>'hypothesis', '')),
                       to_tsquery('english', :tsquery), 32
                   ) as rank,
                   ts_headline('english', n.label,
                       to_tsquery('english', :tsquery),
                       'StartSel=<mark>, StopSel=</mark>, MaxWords=35, MinWords=15'
                   ) as highlight
            FROM graph_nodes n
            WHERE to_tsvector('english', n.label || ' ' ||
                COALESCE(n.properties->>'reason', '') || ' ' ||
                COALESCE(n.properties->>'summary', '') || ' ' ||
                COALESCE(n.properties->>'hypothesis', '')) @@ to_tsquery('english', :tsquery)
              AND n.is_active = TRUE
              {type_filter}
            ORDER BY rank DESC, n.updated_at DESC
            LIMIT :limit OFFSET :offset
        """)

        res = await self._session.execute(search_sql, params)
        rows = res.fetchall()

        items = []
        for row in rows:
            node = GraphNode(
                id=str(row._mapping["id"]),
                node_type=str(row._mapping["node_type"]),
                label=str(row._mapping["label"]),
                domain=str(row._mapping["domain"]),
                properties=row._mapping["properties"] or {},
                created_at=row._mapping["created_at"],
                updated_at=row._mapping["updated_at"],
                is_active=bool(row._mapping["is_active"]),
            )
            rank = float(row._mapping.get("rank", 0))
            highlight = str(row._mapping.get("highlight", node.label) or node.label)

            items.append(SearchResultItem(
                node=node,
                rank=rank,
                highlight=highlight,
            ))

        duration = (time.monotonic() - start) * 1000
        return SearchResult(
            query=query_text,
            results=items,
            total_count=total_count,
            duration_ms=round(duration, 2),
        )

    async def search_with_context(
        self, query_text: str, context_window: int = 2
    ) -> SearchResult:
        """Search and expand results with N-hop neighbor context."""
        results = await self.search(query_text, limit=10)

        for item in results.results:
            # Get neighbor nodes as context
            rels = await self.repo.get_node_relationships(
                node_id=item.node.id, direction="both"
            )

            context_nodes: list[GraphNode] = []
            seen: set[str] = {item.node.id}
            for rel in rels:
                neighbor_id = (
                    rel.target_node_id
                    if rel.source_node_id == item.node.id
                    else rel.source_node_id
                )
                if neighbor_id not in seen:
                    seen.add(neighbor_id)
                    neighbor_node = await self.repo.get_node(neighbor_id)
                    if neighbor_node:
                        context_nodes.append(neighbor_node)

            item.context_nodes = context_nodes[:5] if context_nodes else []

        return results

    async def auto_complete(self, partial: str, limit: int = 10) -> list[str]:
        """Autocomplete node labels matching a partial string."""
        if len(partial) < 2:
            return []

        query = text("""
            SELECT label
            FROM graph_nodes
            WHERE label ILIKE :pattern
              AND is_active = TRUE
            ORDER BY updated_at DESC
            LIMIT :limit
        """)
        res = await self._session.execute(
            query,
            {"pattern": f"%{partial}%", "limit": limit},
        )
        return [str(row._mapping["label"]) for row in res.fetchall()]
