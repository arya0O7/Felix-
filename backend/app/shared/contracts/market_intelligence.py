"""Market Intelligence Pydantic Contracts (Phase 19)."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class IntelligenceSource(BaseModel):
    model_config = ConfigDict(frozen=True)
    id: str
    name: str
    source_type: str
    is_active: bool = True
    config: dict[str, Any] = Field(default_factory=dict)
    health_status: str = "unknown"
    last_fetch_at: datetime | None = None
    error_count: int = 0


class EconomicEvent(BaseModel):
    model_config = ConfigDict(frozen=True)
    id: str
    source_id: str
    currency: str
    event_name: str
    event_time: datetime
    impact_level: str = "medium"
    previous_value: str | None = None
    forecast_value: str | None = None
    actual_value: str | None = None
    category: str = "economic"
    description: str = ""
    is_high_impact: bool = False
    normalized_data: dict[str, Any] = Field(default_factory=dict)
    validation_status: str = "pending"


class MarketStatus(BaseModel):
    model_config = ConfigDict(frozen=True)
    id: str
    source_id: str
    exchange: str
    symbol: str
    status_date: str
    is_open: bool
    reason: str | None = None
    open_time: str | None = None
    close_time: str | None = None
    is_holiday: bool = False


class VolatilityIndex(BaseModel):
    model_config = ConfigDict(frozen=True)
    id: int | None = None
    source_id: str
    symbol: str
    value: float
    change_pct: float | None = None
    timestamp: datetime


class CotReport(BaseModel):
    model_config = ConfigDict(frozen=True)
    id: str
    source_id: str
    symbol: str
    report_date: str
    long_positions: int
    short_positions: int
    net_positions: int
    change_long: int | None = None
    change_short: int | None = None


class BondYield(BaseModel):
    model_config = ConfigDict(frozen=True)
    id: int | None = None
    source_id: str
    country: str
    tenor: str
    yield_value: float
    change_bps: float | None = None
    timestamp: datetime


class IntelligenceValidationLog(BaseModel):
    model_config = ConfigDict(frozen=True)
    id: int | None = None
    source_id: str
    record_id: str
    record_type: str
    status: str
    errors: list[dict[str, Any]] = Field(default_factory=list)
    warnings: list[dict[str, Any]] = Field(default_factory=list)
    validated_at: datetime


class ConnectorHealth(BaseModel):
    model_config = ConfigDict(frozen=True)
    source_id: str
    name: str
    source_type: str
    is_active: bool
    health_status: str
    last_success_at: datetime | None = None
    error_count: int
    uptime_hours: float = 0.0
