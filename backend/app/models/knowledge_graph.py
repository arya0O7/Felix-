"""Knowledge Graph ORM Models (Phase 18).

SQLAlchemy models for the Intelligence & Knowledge Graph Platform.
Stores nodes, relationships, relationship history, graph metadata, and query history.

Architectural decision: PostgreSQL adjacency-list graph with recursive CTEs.
Zero new infrastructure — reuses existing PostgreSQL 16 + asyncpg stack.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    Index,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class GraphNodeModel(Base):
    """Graph node representing an entity in the knowledge graph.

    Each node has a type (instrument, candle, decision, etc.), a human-readable
    label, a domain source module, and flexible JSONB properties.
    """

    __tablename__ = "graph_nodes"
    __table_args__ = (
        Index("ix_graph_nodes_type", "node_type"),
        Index("ix_graph_nodes_domain", "domain"),
        Index("ix_graph_nodes_props", "properties", postgresql_using="gin"),
        Index("ix_graph_nodes_active", "is_active", postgresql_where="is_active = TRUE"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    node_type: Mapped[str] = mapped_column(String(64), nullable=False)
    label: Mapped[str] = mapped_column(String(256), nullable=False)
    domain: Mapped[str] = mapped_column(String(64), nullable=False)
    properties: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    def __repr__(self) -> str:
        return (
            f"<GraphNode {self.id} type={self.node_type} "
            f"label={self.label!r} domain={self.domain}>"
        )


class GraphRelationshipModel(Base):
    """Graph relationship connecting two nodes.

    Relationships are typed (SUPPORTS, CAUSED_BY, etc.) and carry a weight
    for importance scoring. Soft-deleted via is_active flag to preserve history.
    """

    __tablename__ = "graph_relationships"
    __table_args__ = (
        Index("ix_graph_rel_source", "source_node_id"),
        Index("ix_graph_rel_target", "target_node_id"),
        Index("ix_graph_rel_type", "relationship_type"),
        Index(
            "ix_graph_rel_active",
            "is_active",
            postgresql_where="is_active = TRUE",
        ),
        Index(
            "ix_graph_rel_unique",
            "source_node_id",
            "target_node_id",
            "relationship_type",
            unique=True,
            postgresql_where="is_active = TRUE",
        ),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_node_id: Mapped[str] = mapped_column(String(64), nullable=False)
    target_node_id: Mapped[str] = mapped_column(String(64), nullable=False)
    relationship_type: Mapped[str] = mapped_column(String(64), nullable=False)
    weight: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    properties: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    def __repr__(self) -> str:
        return (
            f"<GraphRelationship {self.id} {self.source_node_id} "
            f"--{self.relationship_type}--> {self.target_node_id}>"
        )


class GraphRelationshipHistoryModel(Base):
    """Temporal history of relationship changes.

    Every CREATED, UPDATED, or DEACTIVATED action on a relationship
    is recorded here for time-aware queries and causal analysis.
    """

    __tablename__ = "graph_relationship_history"
    __table_args__ = (
        Index("ix_graph_rel_hist_changed", "changed_at"),
        Index("ix_graph_rel_hist_rel_id", "relationship_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    relationship_id: Mapped[str] = mapped_column(String(64), nullable=False)
    source_node_id: Mapped[str] = mapped_column(String(64), nullable=False)
    target_node_id: Mapped[str] = mapped_column(String(64), nullable=False)
    relationship_type: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(16), nullable=False)
    properties_snapshot: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    weight: Mapped[float] = mapped_column(Float, nullable=False, default=1.0)
    changed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        return (
            f"<GraphRelationshipHistory rel={self.relationship_id} "
            f"action={self.action} at={self.changed_at}>"
        )


class GraphMetadataModel(Base):
    """Graph-level metadata key-value store.

    Stores graph statistics, last rebuild timestamps, configuration,
    and other global graph properties.
    """

    __tablename__ = "graph_metadata"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    value: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        return f"<GraphMetadata key={self.key!r}>"


class GraphQueryHistoryModel(Base):
    """Audit log for graph queries.

    Records every query executed against the graph for performance
    analysis, debugging, and reproducibility.
    """

    __tablename__ = "graph_query_history"
    __table_args__ = (
        Index("ix_graph_query_type", "query_type"),
        Index("ix_graph_query_created", "created_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    query_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    query_type: Mapped[str] = mapped_column(String(32), nullable=False)
    query_params: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    result_summary: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    result_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    duration_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    def __repr__(self) -> str:
        return (
            f"<GraphQueryHistory id={self.query_id} type={self.query_type} "
            f"count={self.result_count} duration={self.duration_ms:.1f}ms>"
        )
