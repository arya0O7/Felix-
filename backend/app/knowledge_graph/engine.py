"""Knowledge Graph Engine — Core Graph Operations (Phase 18).

Provides node/relationship CRUD, path finding, subgraph extraction,
and traversal operations. Delegates persistence to the repository layer.
"""

from __future__ import annotations

import logging
from typing import Any
from uuid import uuid4

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.knowledge_graph.repository import KnowledgeGraphRepository
from app.shared.contracts.knowledge_graph import (
    GraphNode,
    GraphPathResult,
    GraphRelationship,
    GraphRelationshipHistory,
    GraphSubgraph,
)

logger = logging.getLogger(__name__)


class KnowledgeGraphEngine:
    """Core graph operations engine.

    Handles node/relationship CRUD, path finding, subgraph extraction,
    and traversal. All I/O goes through the repository.
    """

    def __init__(self, session: AsyncSession) -> None:
        self.repo = KnowledgeGraphRepository(session)
        self._session = session

    # --- Node Operations ---

    async def upsert_node(
        self,
        node_id: str,
        node_type: str,
        label: str,
        domain: str,
        properties: dict | None = None,
    ) -> GraphNode:
        """Create or update a graph node."""
        return await self.repo.upsert_node(
            node_id=node_id,
            node_type=node_type,
            label=label,
            domain=domain,
            properties=properties,
        )

    async def get_node(self, node_id: str) -> GraphNode | None:
        """Get a single node by ID."""
        return await self.repo.get_node(node_id)

    async def get_nodes(
        self,
        node_types: list[str] | None = None,
        domains: list[str] | None = None,
        limit: int = 100,
        offset: int = 0,
    ) -> list[GraphNode]:
        """List/search nodes with filters."""
        return await self.repo.get_nodes(
            node_types=node_types,
            domains=domains,
            limit=limit,
            offset=offset,
        )

    async def deactivate_node(self, node_id: str) -> bool:
        """Soft-delete a node and its relationships."""
        return await self.repo.deactivate_node(node_id)

    async def count_nodes(
        self,
        node_types: list[str] | None = None,
        domains: list[str] | None = None,
    ) -> int:
        """Count nodes with optional filters."""
        return await self.repo.count_nodes(node_types=node_types, domains=domains)

    # --- Relationship Operations ---

    async def create_relationship(
        self,
        rel_id: str | None = None,
        source_id: str | None = None,
        target_id: str | None = None,
        rel_type: str | None = None,
        weight: float = 1.0,
        properties: dict | None = None,
    ) -> GraphRelationship:
        """Create a relationship between two nodes."""
        rel_id = rel_id or f"rel_{uuid4().hex[:12]}"
        return await self.repo.create_relationship(
            rel_id=rel_id,
            source_id=source_id,
            target_id=target_id,
            rel_type=rel_type,
            weight=weight,
            properties=properties,
        )

    async def get_relationship(self, rel_id: str) -> GraphRelationship | None:
        """Get a single relationship by ID."""
        return await self.repo.get_relationship(rel_id)

    async def get_node_relationships(
        self,
        node_id: str,
        direction: str = "both",
        rel_types: list[str] | None = None,
    ) -> list[GraphRelationship]:
        """Get all relationships for a node."""
        return await self.repo.get_node_relationships(
            node_id=node_id,
            direction=direction,
            rel_types=rel_types,
        )

    async def deactivate_relationship(self, rel_id: str) -> bool:
        """Soft-delete a relationship."""
        return await self.repo.deactivate_relationship(rel_id)

    async def get_relationship_history(
        self, rel_id: str, limit: int = 50
    ) -> list[GraphRelationshipHistory]:
        """Get temporal history of a relationship."""
        return await self.repo.get_relationship_history(rel_id, limit=limit)

    # --- Path Finding ---

    async def find_path(
        self,
        source_id: str,
        target_id: str,
        max_depth: int = 8,
        rel_types: list[str] | None = None,
    ) -> GraphPathResult | None:
        """Find shortest path between two nodes using recursive CTE."""
        # Validate both nodes exist
        source = await self.repo.get_node(source_id)
        target = await self.repo.get_node(target_id)
        if not source or not target:
            return None

        # Recursive CTE traversal
        type_filter = ""
        params: dict = {
            "source_id": source_id,
            "target_id": target_id,
            "max_depth": max_depth,
        }
        if rel_types:
            placeholders = [f":rt_{i}" for i in range(len(rel_types))]
            type_filter = f" AND r.relationship_type IN ({', '.join(placeholders)})"
            for i, rt in enumerate(rel_types):
                params[f"rt_{i}"] = rt

        query = text(f"""
            WITH RECURSIVE path_search AS (
                SELECT
                    r.source_node_id, r.target_node_id, r.relationship_type,
                    r.id as rel_id, r.weight,
                    1 as depth,
                    ARRAY[r.source_node_id, r.target_node_id] as node_path,
                    ARRAY[r.id] as rel_path,
                    r.weight as total_weight
                FROM graph_relationships r
                WHERE r.source_node_id = :source_id
                  AND r.is_active = TRUE
                  {type_filter}

                UNION ALL

                SELECT
                    r.source_node_id, r.target_node_id, r.relationship_type,
                    r.id as rel_id, r.weight,
                    ps.depth + 1,
                    ps.node_path || r.target_node_id,
                    ps.rel_path || r.id,
                    ps.total_weight + r.weight
                FROM graph_relationships r
                INNER JOIN path_search ps
                    ON r.source_node_id = ps.target_node_id
                WHERE ps.depth < :max_depth
                  AND r.is_active = TRUE
                  AND r.target_node_id <> ALL(ps.node_path)
                  {type_filter}
            )
            SELECT *
            FROM path_search
            WHERE target_node_id = :target_id
            ORDER BY depth ASC, total_weight DESC
            LIMIT 1
        """)

        res = await self._session.execute(query, params)
        row = res.fetchone()
        if not row:
            return None

        # Build path result
        node_path = row._mapping["node_path"]
        rel_path = row._mapping["rel_path"]

        # Fetch full node and relationship data
        nodes = []
        for nid in node_path:
            node = await self.repo.get_node(nid)
            if node:
                nodes.append(node)

        relationships = []
        for rid in rel_path:
            rel = await self.repo.get_relationship(rid)
            if rel:
                relationships.append(rel)

        return GraphPathResult(
            nodes=nodes,
            relationships=relationships,
            total_weight=float(row._mapping["total_weight"]),
            depth=int(row._mapping["depth"]),
        )

    async def _assemble_subgraph(
        self,
        visited_nodes: set[str],
        visited_rels: set[str],
        *,
        center_id: str,
        depth: int,
        node_types: list[str] | None = None,
        prefetched_nodes: dict[str, Any] | None = None,
    ) -> GraphSubgraph:
        """Resolve visited ids into full objects and build a :class:`GraphSubgraph`.

        Node lookups reuse ``prefetched_nodes`` when available so ids already
        fetched during BFS are not requested twice. Relationships whose
        endpoints are missing from the result set are dropped.
        """
        cache = prefetched_nodes or {}
        nodes = []
        seen: set[str] = set()
        for nid in visited_nodes:
            if nid in seen:
                continue
            seen.add(nid)
            node = cache.get(nid)
            if node is None:
                node = await self.repo.get_node(nid)
                if node:
                    cache[nid] = node
            if node and (not node_types or node.node_type in node_types):
                nodes.append(node)

        node_ids = {node.id for node in nodes}
        relationships = []
        seen_rel: set[str] = set()
        for rid in visited_rels:
            if rid in seen_rel:
                continue
            seen_rel.add(rid)
            rel = await self.repo.get_relationship(rid)
            if rel and rel.source_node_id in node_ids and rel.target_node_id in node_ids:
                relationships.append(rel)

        return GraphSubgraph(
            nodes=nodes,
            relationships=relationships,
            center_node_id=center_id,
            depth=depth,
        )

    async def extract_subgraph(
        self,
        center_id: str,
        depth: int = 2,
        node_types: list[str] | None = None,
        rel_types: list[str] | None = None,
    ) -> GraphSubgraph:
        """Extract subgraph around a center node."""
        visited_nodes: set[str] = {center_id}
        visited_rels: set[str] = set()
        frontier: set[str] = {center_id}
        fetched_nodes: dict[str, Any] = {}

        for _ in range(depth):
            if not frontier:
                break
            next_frontier: set[str] = set()
            for nid in frontier:
                relationships = await self.repo.get_node_relationships(
                    node_id=nid,
                    direction="both",
                    rel_types=rel_types,
                )
                for rel in relationships:
                    visited_rels.add(rel.id)
                    neighbor = (
                        rel.target_node_id
                        if rel.source_node_id == nid
                        else rel.source_node_id
                    )
                    if neighbor not in visited_nodes:
                        neighbor_node = await self.repo.get_node(neighbor)
                        if neighbor_node and (
                            not node_types or neighbor_node.node_type in node_types
                        ):
                            fetched_nodes[neighbor] = neighbor_node
                            visited_nodes.add(neighbor)
                            next_frontier.add(neighbor)
                        else:
                            # Ghost/type-mismatched nodes are never admitted;
                            # retract them so assembly does not re-fetch.
                            visited_nodes.discard(neighbor)
            frontier = next_frontier

        return await self._assemble_subgraph(
            visited_nodes,
            visited_rels,
            center_id=center_id,
            depth=depth,
            node_types=node_types,
            prefetched_nodes=fetched_nodes,
        )

    async def traverse(
        self,
        start_ids: list[str],
        direction: str = "both",
        rel_types: list[str] | None = None,
        max_depth: int = 4,
        node_filters: dict | None = None,
    ) -> GraphSubgraph:
        """General traversal from start nodes with filters."""
        visited_nodes: set[str] = set(start_ids)
        visited_rels: set[str] = set()
        frontier: set[str] = set(start_ids)

        for _ in range(max_depth):
            if not frontier:
                break
            next_frontier: set[str] = set()
            for nid in frontier:
                relationships = await self.repo.get_node_relationships(
                    node_id=nid,
                    direction=direction,
                    rel_types=rel_types,
                )
                for rel in relationships:
                    visited_rels.add(rel.id)
                    neighbor = (
                        rel.target_node_id
                        if rel.source_node_id == nid
                        else rel.source_node_id
                    )
                    if neighbor not in visited_nodes:
                        visited_nodes.add(neighbor)
                        next_frontier.add(neighbor)
            frontier = next_frontier

        # ``node_filters`` is reserved for future predicate pushdown.
        return await self._assemble_subgraph(
            visited_nodes,
            visited_rels,
            center_id=start_ids[0] if start_ids else "",
            depth=max_depth,
        )
