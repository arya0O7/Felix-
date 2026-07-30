"""Shared Pydantic contracts for Phase 10 Strategy Engine."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.core import clock


class StrategyType(str, Enum):
    """Supported execution strategy types."""

    MARKET_ENTRY = "MarketEntry"
    LIMIT_ENTRY = "LimitEntry"
    STOP_ENTRY = "StopEntry"
    SCALE_IN = "ScaleIn"
    SCALE_OUT = "ScaleOut"
    TIME_BASED = "TimeBasedEntry"
    VOLATILITY_BASED = "VolatilityBasedEntry"
    CONFIRMATION = "ConfirmationEntry"


class StrategyLifecycleStatus(str, Enum):
    """Lifecycle tracking states for an execution strategy."""

    PLANNED = "Planned"
    ACTIVE = "Active"
    PENDING = "Pending"
    MODIFIED = "Modified"
    CANCELLED = "Cancelled"
    COMPLETED = "Completed"
    EXPIRED = "Expired"


class PositionSizingConfig(BaseModel):
    """Position sizing and scaling allocation configuration."""

    model_config = ConfigDict(frozen=True)

    risk_percent: float = Field(default=0.5, ge=0.01, le=5.0, description="Risk allocation % of account equity")
    scale_in: list[float] = Field(
        default_factory=lambda: [100.0],
        description="Percentage allocation stages for scale-in entries (e.g. [40.0, 35.0, 25.0])",
    )


class StrategyScoreBreakdown(BaseModel):
    """Detailed 7-factor strategy evaluation breakdown."""

    model_config = ConfigDict(frozen=True)

    reward_risk_score: float = Field(..., ge=0.0, le=100.0)
    fill_probability_score: float = Field(..., ge=0.0, le=100.0)
    scenario_alignment_score: float = Field(..., ge=0.0, le=100.0)
    market_context_score: float = Field(..., ge=0.0, le=100.0)
    execution_complexity_score: float = Field(..., ge=0.0, le=100.0)
    slippage_risk_score: float = Field(..., ge=0.0, le=100.0)
    liquidity_score: float = Field(..., ge=0.0, le=100.0)
    total_score: float = Field(..., ge=0.0, le=100.0)


class StrategyItem(BaseModel):
    """Structured execution strategy object matching Phase 10 JSON specification."""

    model_config = ConfigDict(frozen=True)

    strategy_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()), description="Unique strategy UUID"
    )
    candidate_id: str | None = Field(default=None, description="Source Trade Candidate ID")
    decision_id: str | None = Field(default=None, description="Source Decision ID")
    symbol: str = Field(..., description="Trading symbol (e.g. EURUSD, ETHUSD)")
    timeframe: str = Field(..., description="Timeframe (e.g. M15, H1)")
    direction: str = Field(..., description="Trade direction (Bullish/Bearish)")
    type: StrategyType | str = Field(..., description="Execution strategy type")
    score: float = Field(..., ge=0.0, le=100.0, description="Objective evaluation score (0-100)")
    score_breakdown: StrategyScoreBreakdown | None = Field(default=None, description="Evaluation score breakdown")
    status: StrategyLifecycleStatus | str = Field(
        default=StrategyLifecycleStatus.PLANNED, description="Strategy lifecycle state"
    )
    entry: float = Field(..., description="Target entry price")
    stop_loss: float = Field(..., description="Stop-loss price level")
    take_profit: list[float] = Field(..., description="Take-profit target price levels")
    position_sizing: PositionSizingConfig = Field(..., description="Position sizing and scale-in rules")
    expected_duration_hours: float = Field(default=4.0, ge=0.1, description="Estimated strategy duration in hours")
    execution_rules: list[str] = Field(
        default_factory=list, description="Mandatory execution and invalidation rules"
    )
    reason: str = Field(..., description="Rationale for strategy formulation")
    created_at: datetime = Field(default_factory=clock.now, description="Creation timestamp")
    updated_at: datetime = Field(default_factory=clock.now, description="Last update timestamp")


class StrategyListResponse(BaseModel):
    """API response contract for listing strategies."""

    model_config = ConfigDict(frozen=True)

    count: int = Field(..., ge=0)
    strategies: list[StrategyItem] = Field(default_factory=list)


class StrategyResponse(BaseModel):
    """API response contract for single strategy detail."""

    model_config = ConfigDict(frozen=True)

    strategy: StrategyItem
