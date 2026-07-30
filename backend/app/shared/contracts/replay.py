"""Shared Pydantic contracts for Phase 9 Simulation & Replay Platform."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
from pydantic import BaseModel, ConfigDict, Field

from app.core import clock


class ReplayStatus(str, Enum):
    """Current playback state of the replay engine."""

    IDLE = "IDLE"
    PLAYING = "PLAYING"
    PAUSED = "PAUSED"
    STOPPED = "STOPPED"
    COMPLETED = "COMPLETED"
    ERROR = "ERROR"


class ReplayMode(str, Enum):
    """Replay execution mode."""

    FULL = "FULL"            # Continuous playback across dataset
    STEP = "STEP"            # Single candle step per invocation
    DECISION = "DECISION"    # Pause automatically when Decision Engine output changes
    RISK = "RISK"            # Pause automatically when Risk Committee rejects trade
    DEBUG = "DEBUG"          # Pause after every engine update


class ReplaySpeed(float, Enum):
    """Playback speed multipliers."""

    SPEED_1X = 1.0
    SPEED_5X = 5.0
    SPEED_10X = 10.0
    SPEED_50X = 50.0
    SPEED_100X = 100.0


class DatasetMetadata(BaseModel):
    """Metadata describing a historical market dataset."""

    model_config = ConfigDict(frozen=True)

    dataset_id: str = Field(..., description="Unique dataset identifier")
    name: str = Field(..., description="Human readable dataset title")
    symbol: str = Field(..., description="Trading symbol (e.g. EURUSD)")
    timeframe: str = Field(..., description="Timeframe (e.g. M15)")
    source: str = Field(default="CSV", description="Data source type (CSV, MT5, etc.)")
    start_time: datetime = Field(..., description="Earliest candle timestamp")
    end_time: datetime = Field(..., description="Latest candle timestamp")
    total_candles: int = Field(default=0, ge=0, description="Total candle count")
    quality_score: float = Field(default=100.0, ge=0.0, le=100.0, description="Dataset completeness/quality score %")
    created_at: datetime = Field(default_factory=clock.now)


class DatasetImportRequest(BaseModel):
    """Request contract for importing a historical dataset."""

    name: str = Field(..., description="Dataset name")
    symbol: str = Field(..., description="Trading symbol")
    timeframe: str = Field(..., description="Timeframe")
    source: str = Field(default="CSV", description="CSV or MT5")
    csv_content: str | None = Field(default=None, description="Raw CSV content string")
    candles: list[dict[str, Any]] = Field(default_factory=list, description="Pre-parsed candles list")


class ReplayStartRequest(BaseModel):
    """Request to initiate a replay session."""

    dataset_id: str = Field(..., description="Dataset to replay")
    mode: ReplayMode = Field(default=ReplayMode.FULL, description="Playback mode")
    speed: ReplaySpeed = Field(default=ReplaySpeed.SPEED_1X, description="Playback speed")
    start_timestamp: datetime | None = Field(default=None, description="Optional start seek point")


class ReplayState(BaseModel):
    """Full operational state of the Replay Engine."""

    model_config = ConfigDict(frozen=True)

    replay_id: str = Field(...)
    dataset_id: str | None = Field(default=None)
    symbol: str | None = Field(default=None)
    timeframe: str | None = Field(default=None)
    status: ReplayStatus = Field(default=ReplayStatus.IDLE)
    mode: ReplayMode = Field(default=ReplayMode.FULL)
    speed: ReplaySpeed = Field(default=ReplaySpeed.SPEED_1X)
    current_timestamp: datetime | None = Field(default=None)
    processed_candles: int = Field(default=0, ge=0)
    total_candles: int = Field(default=0, ge=0)
    progress_pct: float = Field(default=0.0, ge=0.0, le=100.0)
    events_emitted: int = Field(default=0, ge=0)
    started_at: datetime | None = Field(default=None)
    stopped_at: datetime | None = Field(default=None)


class SimulationJournalEntry(BaseModel):
    """Audit log entry recorded during simulation replay."""

    model_config = ConfigDict(frozen=True)

    entry_id: str = Field(...)
    replay_id: str = Field(...)
    timestamp: datetime = Field(..., description="Simulated virtual timestamp")
    engine_name: str = Field(...)
    event_type: str = Field(...)
    payload: dict[str, Any] = Field(default_factory=dict)
    processing_time_ms: float = Field(default=0.0, ge=0.0)
    recorded_at: datetime = Field(default_factory=clock.now)


class ReplayMetrics(BaseModel):
    """Aggregated performance metrics of a simulation run."""

    model_config = ConfigDict(frozen=True)

    replay_id: str = Field(...)
    total_candles_processed: int = Field(default=0)
    total_events_processed: int = Field(default=0)
    avg_engine_latency_ms: float = Field(default=0.0)
    total_pipeline_latency_ms: float = Field(default=0.0)
    decisions_count: int = Field(default=0)
    trade_candidates_count: int = Field(default=0)
    approved_trades_count: int = Field(default=0)
    rejected_trades_count: int = Field(default=0)
    replay_duration_seconds: float = Field(default=0.0)


class ReplaySnapshot(BaseModel):
    """State snapshot for checkpointing and replay restoration."""

    model_config = ConfigDict(frozen=True)

    snapshot_id: str = Field(...)
    replay_id: str = Field(...)
    timestamp: datetime = Field(..., description="Simulated virtual timestamp")
    trigger_reason: str = Field(..., description="Reason snapshot was created (candle, decision, risk, manual)")
    state_data: dict[str, Any] = Field(..., description="Serialized JSON state across all engines")
    created_at: datetime = Field(default_factory=clock.now)


class ReplayInspectionPoint(BaseModel):
    """Complete system state at a specific replay timestamp."""

    model_config = ConfigDict(frozen=True)

    replay_id: str = Field(...)
    timestamp: datetime = Field(...)
    current_candle: dict[str, Any] | None = Field(default=None)
    market_structure: dict[str, Any] | None = Field(default=None)
    smart_money: dict[str, Any] | None = Field(default=None)
    market_context: dict[str, Any] | None = Field(default=None)
    evidence: dict[str, Any] | None = Field(default=None)
    scenarios: list[dict[str, Any]] = Field(default_factory=list)
    decision: dict[str, Any] | None = Field(default=None)
    risk_approval: dict[str, Any] | None = Field(default=None)
    journal_entries: list[SimulationJournalEntry] = Field(default_factory=list)
