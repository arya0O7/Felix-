"""SQLAlchemy ORM Models for Decision Engine.

Stores decisions, timeline logs, trade candidates, and policy configurations.
"""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Float, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class DecisionModel(Base):
    """Persisted decision record."""

    __tablename__ = "decisions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    lifecycle_status: Mapped[str] = mapped_column(
        String(32), index=True, nullable=False
    )
    selected_scenario: Mapped[str | None] = mapped_column(String(128), nullable=True)
    opportunity_score: Mapped[float] = mapped_column(Float, nullable=False)
    decision_confidence: Mapped[int] = mapped_column(Integer, nullable=False)
    supporting_evidence_count: Mapped[int] = mapped_column(Integer, nullable=False)
    conflicting_evidence_count: Mapped[int] = mapped_column(Integer, nullable=False)
    summary: Mapped[str] = mapped_column(String(512), nullable=False)
    explanation: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    rejected_scenarios: Mapped[list[dict]] = mapped_column(JSON, nullable=False)
    score_breakdown: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )


class DecisionTimelineModel(Base):
    """Historical timeline audit log for decision updates and state transitions."""

    __tablename__ = "decision_timeline"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    decision_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    old_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    old_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    new_score: Mapped[float] = mapped_column(Float, nullable=False)
    reason: Mapped[str] = mapped_column(String(256), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )


class TradeCandidateModel(Base):
    """Persisted trade candidate record created when status is TRADE_CANDIDATE."""

    __tablename__ = "trade_candidates"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    decision_id: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    scenario_title: Mapped[str] = mapped_column(String(128), nullable=False)
    entry_zone: Mapped[str] = mapped_column(String(128), nullable=False)
    invalidation_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    target_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    risk_reward_ratio: Mapped[float | None] = mapped_column(Float, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )


class DecisionPolicyConfigModel(Base):
    """Persisted decision policy configuration per symbol and timeframe."""

    __tablename__ = "decision_policy_configs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), index=True, nullable=False)
    min_opportunity_score: Mapped[float] = mapped_column(Float, nullable=False)
    min_scenario_probability: Mapped[float] = mapped_column(Float, nullable=False)
    min_evidence_confidence: Mapped[int] = mapped_column(Integer, nullable=False)
    max_conflicting_evidence: Mapped[int] = mapped_column(Integer, nullable=False)
    max_scenario_age_hours: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )
