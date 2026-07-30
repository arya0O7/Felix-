"""SQLAlchemy ORM models for Phase 12 Explainability & Audit Engine."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Float, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core import clock
from app.models.base import Base


class AuditRecordModel(Base):
    """Database table for immutable audit records."""

    __tablename__ = "audit_records"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    audit_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    decision_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    trace_complete: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    engine_versions_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    configuration_version: Mapped[str] = mapped_column(String(32), nullable=False, default="2026.07")
    decision_story: Mapped[str] = mapped_column(Text, nullable=False, default="")
    timeline_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    reproducible: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    trace_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    configuration_snapshot_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=clock.now, index=True
    )


class DecisionTraceModel(Base):
    """Database table for decision trace chains."""

    __tablename__ = "decision_traces"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    trace_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    decision_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    candidate_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False, default="M15")
    direction: Mapped[str] = mapped_column(String(16), nullable=False, default="Bullish")
    steps_json: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    trace_complete: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=clock.now
    )


class TimelineEventModel(Base):
    """Database table for audit timeline entries."""

    __tablename__ = "audit_timeline_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    event_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    engine: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=clock.now, index=True
    )
    duration_ms: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    version: Mapped[str] = mapped_column(String(32), nullable=False, default="1.0.0")
    input_references_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    output_references_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)


class ConfigurationSnapshotModel(Base):
    """Database table for exact configuration snapshots."""

    __tablename__ = "config_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    snapshot_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    configuration_version: Mapped[str] = mapped_column(String(32), nullable=False, default="2026.07")
    risk_limits_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    evidence_weights_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    strategy_config_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    digital_twin_config_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=clock.now
    )


class TradeStoryModel(Base):
    """Database table for trade story narratives."""

    __tablename__ = "trade_stories"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    story_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    decision_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    market_summary: Mapped[str] = mapped_column(Text, nullable=False)
    structural_analysis: Mapped[str] = mapped_column(Text, nullable=False)
    institutional_activity: Mapped[str] = mapped_column(Text, nullable=False)
    context: Mapped[str] = mapped_column(Text, nullable=False)
    evidence_evaluation: Mapped[str] = mapped_column(Text, nullable=False)
    scenario_analysis: Mapped[str] = mapped_column(Text, nullable=False)
    decision_rationale: Mapped[str] = mapped_column(Text, nullable=False)
    strategy_selection: Mapped[str] = mapped_column(Text, nullable=False)
    digital_twin_stress_test: Mapped[str] = mapped_column(Text, nullable=False)
    risk_review: Mapped[str] = mapped_column(Text, nullable=False)
    final_outcome: Mapped[str] = mapped_column(Text, nullable=False)
    full_narrative: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=clock.now
    )
