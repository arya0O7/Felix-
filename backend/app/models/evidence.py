"""Evidence ORM Models.

SQLAlchemy models for persisting evidence items, evidence event timeline logs,
composite evidence snapshots, and evidence category weight configurations.
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class EvidenceItemModel(Base):
    """Evidence item database records."""

    __tablename__ = "evidence_items"
    __table_args__ = (
        Index("ix_evidence_symbol_tf_ts", "symbol", "timeframe", "timestamp"),
        Index("ix_evidence_category_active", "category", "active"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    strength: Mapped[int] = mapped_column(Integer, nullable=False)
    confidence: Mapped[int] = mapped_column(Integer, nullable=False)
    weight: Mapped[float] = mapped_column(Float, nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )


class EvidenceTimelineModel(Base):
    """Evidence lifecycle event log records (CREATED, UPDATED, EXPIRED, INVALIDATED)."""

    __tablename__ = "evidence_timeline"
    __table_args__ = (
        Index("ix_timeline_evidence_id", "evidence_id"),
        Index("ix_timeline_symbol_ts", "symbol", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    evidence_id: Mapped[str] = mapped_column(String(64), nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class CompositeEvidenceSnapshotModel(Base):
    """Composite evidence score snapshot database records."""

    __tablename__ = "composite_evidence_snapshots"
    __table_args__ = (
        Index("ix_comp_evidence_symbol_tf_ts", "symbol", "timeframe", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    bullish_score: Mapped[int] = mapped_column(Integer, nullable=False)
    bearish_score: Mapped[int] = mapped_column(Integer, nullable=False)
    neutral_score: Mapped[int] = mapped_column(Integer, nullable=False)
    active_evidence: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )


class EvidenceWeightConfigModel(Base):
    """Configurable evidence category weights table."""

    __tablename__ = "evidence_weight_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    market_structure: Mapped[float] = mapped_column(Float, nullable=False, default=0.25)
    smart_money: Mapped[float] = mapped_column(Float, nullable=False, default=0.30)
    market_context: Mapped[float] = mapped_column(Float, nullable=False, default=0.20)
    indicators: Mapped[float] = mapped_column(Float, nullable=False, default=0.15)
    participation: Mapped[float] = mapped_column(Float, nullable=False, default=0.10)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
