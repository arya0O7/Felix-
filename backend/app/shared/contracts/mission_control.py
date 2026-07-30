"""Shared Pydantic contracts for Phase 16 Mission Control & Operations Platform."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.core import clock


class UserRole(str, Enum):
    """User RBAC roles."""

    ADMINISTRATOR = "Administrator"
    OPERATOR = "Operator"
    ANALYST = "Analyst"
    VIEWER = "Viewer"


class AlertSeverity(str, Enum):
    """Alert severity levels."""

    CRITICAL = "Critical"
    WARNING = "Warning"
    INFO = "Info"


class SystemHealthStatus(BaseModel):
    """System health and infrastructure status contract."""

    model_config = ConfigDict(frozen=True)

    status: str = Field(default="Healthy")
    cpu_usage_pct: float = Field(default=12.5, ge=0.0, le=100.0)
    memory_usage_mb: float = Field(default=256.0, ge=0.0)
    event_queue_size: int = Field(default=0, ge=0)
    event_throughput_per_sec: float = Field(default=450.0, ge=0.0)
    processing_latency_ms: float = Field(default=8.5, ge=0.0)
    database_connected: bool = Field(default=True)
    broker_connected: bool = Field(default=True)
    engine_statuses: dict[str, str] = Field(
        default_factory=lambda: {
            "MarketData": "Running",
            "MarketStructure": "Running",
            "SmartMoney": "Running",
            "MarketContext": "Running",
            "Evidence": "Running",
            "Scenarios": "Running",
            "Decision": "Running",
            "Strategy": "Running",
            "DigitalTwin": "Running",
            "RiskCommittee": "Running",
            "Replay": "Idle",
            "PaperTrading": "Running",
            "Execution": "Running",
            "Audit": "Running",
        }
    )
    checked_at: datetime = Field(default_factory=clock.now)


class SystemAlert(BaseModel):
    """System alert contract."""

    model_config = ConfigDict(frozen=True)

    alert_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    severity: AlertSeverity | str = Field(...)
    title: str = Field(...)
    message: str = Field(...)
    engine: str = Field(...)
    acknowledged: bool = Field(default=False)
    acknowledged_by: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=clock.now)


class DashboardOverview(BaseModel):
    """Consolidated dashboard metrics overview."""

    model_config = ConfigDict(frozen=True)

    system_status: str = Field(default="Healthy")
    total_trades_today: int = Field(default=12, ge=0)
    daily_pnl_usd: float = Field(default=1450.0)
    win_rate_pct: float = Field(default=75.0)
    current_drawdown_pct: float = Field(default=1.2)
    open_positions_count: int = Field(default=3, ge=0)
    active_alerts_count: int = Field(default=1, ge=0)
    event_throughput_per_sec: float = Field(default=450.0)
    updated_at: datetime = Field(default_factory=clock.now)


class ConfigVersionItem(BaseModel):
    """Versioned configuration entry contract."""

    model_config = ConfigDict(frozen=True)

    version_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    scope: str = Field(...)  # RiskPolicy, Strategy, EvidenceWeights, etc.
    version_number: int = Field(default=1, ge=1)
    parameters: dict[str, Any] = Field(default_factory=dict)
    author: str = Field(default="admin")
    description: str = Field(default="Configuration update")
    created_at: datetime = Field(default_factory=clock.now)


class UserItem(BaseModel):
    """System user contract."""

    model_config = ConfigDict(frozen=True)

    user_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    username: str = Field(...)
    email: str = Field(...)
    role: UserRole | str = Field(default=UserRole.VIEWER)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=clock.now)


class ReportItem(BaseModel):
    """Operational report metadata contract."""

    model_config = ConfigDict(frozen=True)

    report_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str = Field(...)
    report_type: str = Field(...)  # Daily, Weekly, Monthly, Risk, Audit
    date_range: str = Field(...)
    metrics_summary: dict[str, Any] = Field(default_factory=dict)
    generated_at: datetime = Field(default_factory=clock.now)


class SystemAlertListResponse(BaseModel):
    """API response for alerts list."""

    model_config = ConfigDict(frozen=True)

    count: int = Field(..., ge=0)
    alerts: list[SystemAlert] = Field(default_factory=list)


class UserListResponse(BaseModel):
    """API response for users list."""

    model_config = ConfigDict(frozen=True)

    count: int = Field(..., ge=0)
    users: list[UserItem] = Field(default_factory=list)


class ReportListResponse(BaseModel):
    """API response for reports list."""

    model_config = ConfigDict(frozen=True)

    count: int = Field(..., ge=0)
    reports: list[ReportItem] = Field(default_factory=list)
