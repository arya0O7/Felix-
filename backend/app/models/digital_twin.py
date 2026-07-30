"""SQLAlchemy ORM models for Phase 11 Digital Twin Engine."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, Float, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.core import clock
from app.models.base import Base


class DigitalTwinRunModel(Base):
    """Database table for digital twin simulation runs."""

    __tablename__ = "digital_twin_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    run_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    strategy_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    simulations_count: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    modes_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    config_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="COMPLETED")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=clock.now
    )


class DigitalTwinReportModel(Base):
    """Database table for persisted Digital Twin reports."""

    __tablename__ = "digital_twin_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    report_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    strategy_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    run_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    simulations: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    expected_return: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    expected_drawdown: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    worst_drawdown: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    expected_win_rate: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    profit_factor: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    robustness: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    approval_recommendation: Mapped[str] = mapped_column(String(32), nullable=False, default="PASS")
    warnings_json: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    metrics_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    failure_analysis_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=clock.now, index=True
    )
