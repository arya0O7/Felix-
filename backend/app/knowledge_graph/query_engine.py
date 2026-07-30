"""Graph Query Engine — Recursive CTE Traversals (Phase 18).

Handles complex graph queries using PostgreSQL recursive CTEs:
shortest path, all paths, neighbors, connected components,
PageRank, and betweenness centrality approximations.
"""

from __future__ import annotations

import logging
from collections import Counter

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.knowledge_graph.repository import KnowledgeGraphRepository
from app.shared.contracts.knowledge_graph import (
    GraphNode,
    GraphPathResult,
    GraphRelationship,
    GraphSubgraph,
)

logger = logging.getLogger(__name__)


class GraphQueryEngine:
    """Advanced graph query engine using PostgreSQL recursive CTEs."""

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self.repo = KnowledgeGraphRepository(session)

    async def shortest_path(
        self,
        source_id: str,
        target_id: str,
        max_depth: int = 8,
        rel_types: list[str] | None = None,
    ) -> GraphPathResult | None:
        """Find shortest path between two nodes.

        Uses BFS via recursive CTE for optimal path finding.
        Returns first path found (shortest by depth).
        """
        type_filter = ""
        params: dict = {
            "source_id": source_id,
            "target_id": target_id,
            "max_depth": max_depth,
        }
        if rel_types:
            placeholders = [f":rt_{i}" for i, _ in enumerate(rel_types)]
            type_filter = f" AND r.relationship_type IN ({', '.join(placeholders)})"
            for i, rt in enumerate(rel_types):
                params[f"rt_{i}"] = rt

        query = text(f"""
            WITH RECURSIVE bfs AS (
                SELECT
                    r.source_node_id, r.target_node_id,
                    r.id as rel_id, r.relationship_type, r.weight,
                    1 as depth,
                    ARRAY[r.source_node_id, r.target_node_id] as node_path,
                    ARRAY[r.id] as rel_path
                FROM graph_relationships r
                WHERE r.source_node_id = :source_id
                  AND r.is_active = TRUE
                  {type_filter}

                UNION ALL

                SELECT
                    r.source_node_id, r.target_node_id,
                    r.id, r.relationship_type, r.weight,
                    bfs.depth + 1,
                    bfs.node_path || r.target_node_id,
                    bfs.rel_path || r.id
                FROM graph_relationships r
                INNER JOIN bfs ON r.source_node_id = bfs.target_node_id
                WHERE bfs.depth < :max_depth
                  AND r.is_active = TRUE
                  AND r.target_node_id <> ALL(bfs.node_path)
                  {type_filter}
            )
            SELECT *
            FROM bfs
            WHERE target_node_id = :target_id
            ORDER BY depth ASC
            LIMIT 1
        """)

        res = await self._session.execute(query, params)
        row = res.fetchone()
        if not row:
            return None

        node_path = row._mapping["node_path"]
        rel_path = row._mapping["rel_path"]

        nodes, relationships = [], []
        for nid in node_path:
            node = await self.repo.get_node(nid)
            if node:
                nodes.append(node)
        for rid in rel_path:
            rel = await self.repo.get_relationship(rid)
            if rel:
                relationships.append(rel)

        return GraphPathResult(
            nodes=nodes,
            relationships=relationships,
            total_weight=sum(r.weight for r in relationships),
            depth=int(row._mapping["depth"]),
        )

    async def all_paths(
        self,
        source_id: str,
        target_id: str,
        max_depth: int = 4,
        rel_types: list[str] | None = None,
    ) -> list[GraphPathResult]:
        """Find all paths between two nodes (depth-limited)."""
        type_filter = ""
        params: dict = {
            "source_id": source_id,
            "target_id": target_id,
            "max_depth": max_depth,
        }
        if rel_types:
            placeholders = [f":rt_{i}" for i, _ in enumerate(rel_types)]
            type_filter = f" AND r.relationship_type IN ({', '.join(placeholders)})"
            for i, rt in enumerate(rel_types):
                params[f"rt_{i}"] = rt

        query = text(f"""
            WITH RECURSIVE bfs AS (
                SELECT
                    r.source_node_id, r.target_node_id,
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
                    r.source_node_id, r.target_node_id,
                    r.id, r.weight,
                    bfs.depth + 1,
                    bfs.node_path || r.target_node_id,
                    bfs.rel_path || r.id,
                    bfs.total_weight + r.weight
                FROM graph_relationships r
                INNER JOIN bfs ON r.source_node_id = bfs.target_node_id
                WHERE bfs.depth < :max_depth
                  AND r.is_active = TRUE
                  AND r.target_node_id <> ALL(bfs.node_path)
                  {type_filter}
            )
            SELECT *
            FROM bfs
            WHERE target_node_id = :target_id
            ORDER BY depth ASC, total_weight DESC
            LIMIT 50
        """)

        res = await self._session.execute(query, params)
        rows = res.fetchall()

        results = []
        for row in rows:
            node_path = row._mapping["node_path"]
            rel_path = row._mapping["rel_path"]
            nodes, relationships = [], []
            for nid in node_path:
                node = await self.repo.get_node(nid)
                if node:
                    nodes.append(node)
            for rid in rel_path:
                rel = await self.repo.get_relationship(rid)
                if rel:
                    relationships.append(rel)

            results.append(GraphPathResult(
                nodes=nodes,
                relationships=relationships,
                total_weight=float(row._mapping["total_weight"]),
                depth=int(row._mapping["depth"]),
            ))

        return results

    async def neighbors(
        self,
        node_id: str,
        depth: int = 1,
        direction: str = "both",
        rel_types: list[str] | None = None,
    ) -> GraphSubgraph:
        """Get neighborhood around a node up to N hops."""
        return await self._traverse(
            start_ids=[node_id],
            direction=direction,
            rel_types=rel_types,
            max_depth=depth,
        )

    async def connected_components(self) -> list[list[GraphNode]]:
        """Find all connected components in the graph.

        Uses iterative SQL approach: for each unvisited node,
        BFS-traverse to find its entire component.
        """
        # Get all active node IDs
        all_nodes = await self.repo.get_nodes(limit=100000)
        node_ids = {n.id for n in all_nodes}
        components: list[list[GraphNode]] = []

        while node_ids:
            # Pick a start node
            start_id = next(iter(node_ids))
            # BFS from start
            subgraph = await self._traverse(
                start_ids=[start_id],
                direction="both",
                max_depth=10,
            )
            component_ids = {n.id for n in subgraph.nodes}
            # Filter to nodes in this component
            component_nodes = [n for n in all_nodes if n.id in component_ids]
            if component_nodes:
                components.append(component_nodes)
            # Remove from unvisited
            node_ids -= component_ids

        return components

    async def pagerank(
        self,
        iterations: int = 20,
        damping: float = 0.85,
        max_nodes: int = 1000,
    ) -> dict[str, float]:
        """Simple iterative PageRank approximation.

        Uses SQL-based iterative computation. For large graphs >1000 nodes,
        this is an approximation centered on the most connected subgraph.
        """
        scores: dict[str, float] = {}
        node_ids: list[str] = []
        out_degree: dict[str, int] = {}

        # Get high-degree nodes first
        query = text("""
            SELECT n.id,
                   (SELECT COUNT(*) FROM graph_relationships r
                    WHERE (r.source_node_id = n.id OR r.target_node_id = n.id)
                      AND r.is_active = TRUE) as degree
            FROM graph_nodes n
            WHERE n.is_active = TRUE
            ORDER BY degree DESC
            LIMIT :max_nodes
        """)
        res = await self._session.execute(query, {"max_nodes": max_nodes})
        rows = res.fetchall()

        for row in rows:
            nid = str(row._mapping["id"])
            node_ids.append(nid)
            scores[nid] = 1.0 / max(min(len(rows), max_nodes), 1)

        # Iterative computation
        for _ in range(iterations):
            new_scores: dict[str, float] = {}
            for nid in node_ids:
                # Get neighbors
                out_count = 0
                neighbor_contrib = 0.0
                rels = await self.repo.get_node_relationships(nid, direction="out")
                out_count = len(rels)
                for rel in rels:
                    neighbor = rel.target_node_id
                    if neighbor in scores:
                        n_out = len(
                            await self.repo.get_node_relationships(
                                neighbor, direction="out"
                            )
                        )
                        if n_out > 0:
                            neighbor_contrib += scores.get(neighbor, 0) / n_out

                rank = (1 - damping) / max(len(node_ids), 1) + damping * neighbor_contrib
                new_scores[nid] = rank

            scores = new_scores

        # Normalize
        total = sum(scores.values())
        if total > 0:
            scores = {k: v / total for k, v in scores.items()}

        return dict(sorted(scores.items(), key=lambda x: x[1], reverse=True))

    async def betweenness_centrality(
        self, sample_size: int = 100
    ) -> dict[str, float]:
        """Approximate betweenness centrality using node sampling.

        For each sampled node, runs BFS and counts how many shortest
        paths pass through each other node. Approximation because computing
        exact betweenness is O(n^3) on general graphs.
        """
        centrality: Counter[str] = Counter()
        all_nodes = await self.repo.get_nodes(limit=100000)

        # Sample subset of nodes as sources
        sampled = all_nodes[: min(sample_size, len(all_nodes))]

        for i, source in enumerate(sampled):
            if i % 10 == 0 and i > 0:
                logger.info(
                    "betweenness_centrality: %d/%d sampled", i, len(sampled)
                )
            source_id = source.id
            # BFS from source
            query = text("""
                WITH RECURSIVE bfs AS (
                    SELECT
                        r.source_node_id, r.target_node_id,
                        1 as depth,
                        ARRAY[r.target_node_id] as path
                    FROM graph_relationships r
                    WHERE r.source_node_id = :source_id
                      AND r.is_active = TRUE

                    UNION ALL

                    SELECT
                        r.source_node_id, r.target_node_id,
                        bfs.depth + 1,
                        bfs.path || r.target_node_id
                    FROM graph_relationships r
                    INNER JOIN bfs ON r.source_node_id = bfs.target_node_id
                    WHERE bfs.depth < 5
                      AND r.is_active = TRUE
                      AND r.target_node_id <> ALL(bfs.path)
                )
                SELECT target_node_id, depth, path
                FROM bfs
                ORDER BY depth
            """)
            res = await self._session.execute(query, {"source_id": source_id})
            rows = res.fetchall()

            # For each target, the path nodes (excluding source and target)
            # get 1/len(path) contribution to betweenness
            for row in rows:
                path = row._mapping["path"]
                target = row._mapping["target_node_id"]
                if len(path) > 3:  # At least 2 intermediate nodes
                    for intermediate in path[:-1]:
                        centrality[intermediate] += 1.0 / len(path)

        # Normalize
        max_val = max(centrality.values()) if centrality else 1.0
        return {k: v / max_val for k, v in centrality.items()}

    async def _traverse(
        self,
        start_ids: list[str],
        direction: str = "both",
        rel_types: list[str] | None = None,
        max_depth: int = 3,
    ) -> GraphSubgraph:
        """Internal: recursive CTE-based graph traversal."""
        from sqlalchemy import or_

        # Direction filter in SQL
        dir_conditions = []
        if direction in ("out", "both"):
            dir_conditions.append("r.source_node_id = ANY(:start_ids)")
        if direction in ("in", "both"):
            dir_conditions.append("r.target_node_id = ANY(:start_ids)")

        if not dir_conditions:
            return GraphSubgraph(
                nodes=[], relationships=[], center_node_id=start_ids[0] if start_ids else "",
                depth=0,
            )

        dir_sql = " OR ".join(dir_conditions)

        type_filter = ""
        params: dict = {
            "start_ids": start_ids,
            "max_depth": max_depth,
        }
        if rel_types:
            placeholders = [f":rt_{i}" for i, _ in enumerate(rel_types)]
            type_filter = f" AND r.relationship_type IN ({', '.join(placeholders)})"
            for i, rt in enumerate(rel_types):
                params[f"rt_{i}"] = rt

        query = text(f"""
            WITH RECURSIVE traversal AS (
                SELECT
                    r.id, r.source_node_id, r.target_node_id,
                    r.relationship_type, r.weight,
                    1 as depth
                FROM graph_relationships r
                WHERE ({dir_sql})
                  AND r.is_active = TRUE
                  {type_filter}

                UNION ALL

                SELECT
                    r.id, r.source_node_id, r.target_node_id,
                    r.relationship_type, r.weight,
                    t.depth + 1
                FROM graph_relationships r
                INNER JOIN traversal t ON r.source_node_id = t.target_node_id
                WHERE t.depth < :max_depth
                  AND r.is_active = TRUE
                  {type_filter}
            )
            SELECT DISTINCT id, source_node_id, target_node_id,
                   relationship_type, weight, depth
            FROM traversal
            ORDER BY depth
        """)

        res = await self._session.execute(query, params)
        rows = res.fetchall()

        node_ids: set[str] = set(start_ids)
        rel_ids: set[str] = set()
        for row in rows:
            node_ids.add(str(row._mapping["source_node_id"]))
            node_ids.add(str(row._mapping["target_node_id"]))
            rel_ids.add(str(row._mapping["id"]))

        nodes, relationships = [], []
        for nid in node_ids:
            node = await self.repo.get_node(nid)
            if node:
                nodes.append(node)
        for rid in rel_ids:
            rel = await self.repo.get_relationship(rid)
            if rel:
                relationships.append(rel)

        return GraphSubgraph(
            nodes=nodes,
            relationships=relationships,
            center_node_id=start_ids[0] if start_ids else "",
            depth=max_depth,
        )
