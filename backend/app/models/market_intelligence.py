"""Market Intelligence ORM Models (Phase 19).

Stores economic calendar events, market status data, volatility indices,
bond yields, COT data, source metadata, and validation history.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import Boolean, DateTime, Float, Index, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class IntelligenceSourceModel(Base):
    """Registered intelligence source/connector metadata."""

    __tablename__ = "intelligence_sources"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    source_type: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    config_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    last_fetch_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_success_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_count: Mapped[int] = mapped_column(Integer, default=0)
    health_status: Mapped[str] = mapped_column(String(16), default="unknown")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class EconomicEventModel(Base):
    """Economic calendar events (GDP, NFP, CPI, central bank rates, etc.)."""

    __tablename__ = "economic_events"
    __table_args__ = (
        Index("ix_econ_event_time", "event_time"),
        Index("ix_econ_event_impact", "impact_level"),
        Index("ix_econ_event_currency", "currency"),
        Index("ix_econ_event_scheduled", "scheduled_at"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    currency: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    event_name: Mapped[str] = mapped_column(String(256), nullable=False)
    event_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    impact_level: Mapped[str] = mapped_column(String(16), nullable=False)
    previous_value: Mapped[str | None] = mapped_column(String(64), nullable=True)
    forecast_value: Mapped[str | None] = mapped_column(String(64), nullable=True)
    actual_value: Mapped[str | None] = mapped_column(String(64), nullable=True)
    category: Mapped[str] = mapped_column(String(32), nullable=False, default="economic")
    description: Mapped[str] = mapped_column(Text, default="")
    is_high_impact: Mapped[bool] = mapped_column(Boolean, default=False, index=True)
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc), index=True
    )
    normalized_data: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    source_raw: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    validation_status: Mapped[str] = mapped_column(String(16), default="pending")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class MarketStatusModel(Base):
    """Market status records (open/closed, holidays, special sessions)."""

    __tablename__ = "market_statuses"
    __table_args__ = (
        Index("ix_mkt_status_exchange", "exchange"),
        Index("ix_mkt_status_date", "status_date"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    exchange: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    status_date: Mapped[str] = mapped_column(String(16), nullable=False)  # YYYY-MM-DD
    is_open: Mapped[bool] = mapped_column(Boolean, nullable=False)
    reason: Mapped[str | None] = mapped_column(String(256), nullable=True)
    open_time: Mapped[str | None] = mapped_column(String(8), nullable=True)  # HH:MM UTC
    close_time: Mapped[str | None] = mapped_column(String(8), nullable=True)
    is_holiday: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class VolatilityIndexModel(Base):
    """Volatility index records (VIX, VSTOXX, etc.)."""

    __tablename__ = "volatility_indices"
    __table_args__ = (
        Index("ix_vix_symbol_ts", "symbol", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    change_pct: Mapped[float | None] = mapped_column(Float, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class CotReportModel(Base):
    """CFTC Commitment of Traders report data."""

    __tablename__ = "cot_reports"
    __table_args__ = (
        Index("ix_cot_symbol_ts", "symbol", "report_date"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    report_date: Mapped[str] = mapped_column(String(16), nullable=False)
    long_positions: Mapped[int] = mapped_column(Integer, nullable=False)
    short_positions: Mapped[int] = mapped_column(Integer, nullable=False)
    net_positions: Mapped[int] = mapped_column(Integer, nullable=False)
    change_long: Mapped[int | None] = mapped_column(Integer, nullable=True)
    change_short: Mapped[int | None] = mapped_column(Integer, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class BondYieldModel(Base):
    """Government bond yield data."""

    __tablename__ = "bond_yields"
    __table_args__ = (
        Index("ix_bond_country_ts", "country", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    country: Mapped[str] = mapped_column(String(16), nullable=False, index=True)
    tenor: Mapped[str] = mapped_column(String(8), nullable=False)  # 2Y, 5Y, 10Y, 30Y
    yield_value: Mapped[float] = mapped_column(Float, nullable=False)
    change_bps: Mapped[float | None] = mapped_column(Float, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class IntelligenceValidationLogModel(Base):
    """Validation history for all incoming intelligence data."""

    __tablename__ = "intelligence_validation_logs"
    __table_args__ = (
        Index("ix_intel_val_source", "source_id"),
        Index("ix_intel_val_time", "validated_at"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    source_id: Mapped[str] = mapped_column(String(64), index=True)
    record_id: Mapped[str] = mapped_column(String(64), index=True)
    record_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False)  # passed, failed, rejected
    errors: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    warnings: Mapped[list[dict[str, Any]]] = mapped_column(JSON, default=list)
    validated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
