"""Scenario Intelligence Engine Shared Contracts.

Pydantic models and schemas for Scenario objects, lifecycle statuses, ranking criteria,
conflict resolutions, and API responses.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
import uuid

from pydantic import BaseModel, ConfigDict, Field


class ScenarioType(str, Enum):
    """Supported market scenario classifications."""

    TREND_CONTINUATION = "TrendContinuation"
    PULLBACK = "Pullback"
    BREAKOUT = "Breakout"
    REVERSAL = "Reversal"
    RANGE_CONTINUATION = "RangeContinuation"
    LIQUIDITY_SWEEP = "LiquiditySweep"
    FAILED_BREAKOUT = "FailedBreakout"
    COMPRESSION = "Compression"
    EXPANSION = "Expansion"


class ScenarioStatus(str, Enum):
    """Lifecycle states of a market scenario."""

    CREATED = "Created"
    ACTIVE = "Active"
    CONFIRMED = "Confirmed"
    INVALIDATED = "Invalidated"
    EXPIRED = "Expired"
    ARCHIVED = "Archived"


class ScenarioItem(BaseModel):
    """Single market scenario object."""

    model_config = ConfigDict(frozen=True)

    id: str = Field(
        default_factory=lambda: str(uuid.uuid4()), description="Unique scenario ID"
    )
    symbol: str = Field(..., description="Trading symbol")
    timeframe: str = Field(..., description="Candle timeframe")
    title: str = Field(..., description="Human-readable scenario title")
    type: ScenarioType | str = Field(..., description="Scenario classification type")
    status: ScenarioStatus | str = Field(
        default=ScenarioStatus.CREATED, description="Lifecycle status"
    )
    probability: float = Field(
        ..., ge=0.0, le=1.0, description="Quantified scenario probability (0.0 to 1.0)"
    )
    confidence: int = Field(
        ..., ge=0, le=100, description="Confidence score (0 to 100)"
    )
    expected_move_percent: float = Field(
        ..., description="Expected price move percentage"
    )
    expected_duration: str = Field(
        ..., description="Estimated duration (e.g. 2-6 hours)"
    )
    trigger_conditions: list[str] = Field(
        default_factory=list, description="Conditions required to trigger scenario"
    )
    invalidation_conditions: list[str] = Field(
        default_factory=list, description="Conditions that invalidate scenario"
    )
    supporting_evidence: list[str] = Field(
        default_factory=list, description="List of supporting evidence descriptions"
    )
    risk_level: str = Field(
        default="Medium", description="Risk level (Low, Medium, High, Extreme)"
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of creation/update",
    )


class ScenarioRankingCriteria(BaseModel):
    """Weighted criteria for ranking market scenarios."""

    model_config = ConfigDict(frozen=True)

    evidence_weight: float = Field(default=0.30, ge=0.0, le=1.0)
    structure_weight: float = Field(default=0.25, ge=0.0, le=1.0)
    smart_money_weight: float = Field(default=0.20, ge=0.0, le=1.0)
    context_weight: float = Field(default=0.15, ge=0.0, le=1.0)
    risk_weight: float = Field(default=0.05, ge=0.0, le=1.0)
    freshness_weight: float = Field(default=0.05, ge=0.0, le=1.0)


class ScenarioConflict(BaseModel):
    """Represents conflict between competing market scenarios."""

    model_config = ConfigDict(frozen=True)

    symbol: str
    timeframe: str
    preferred_scenario_id: str
    preferred_title: str
    competing_scenario_id: str
    competing_title: str
    conflict_type: str = Field(
        ..., description="Direct opposite bias or structural conflict"
    )
    preference_rationale: str = Field(
        ..., description="Explainable reason for preference"
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class ScenarioResponse(BaseModel):
    """API response contract for a scenario with rank and conflicts."""

    model_config = ConfigDict(frozen=True)

    scenario: ScenarioItem
    rank: int = Field(..., description="Rank among active scenarios (1-indexed)")
    total_active: int = Field(
        ..., description="Total active scenarios for symbol/timeframe"
    )
    conflicts: list[ScenarioConflict] = Field(default_factory=list)


class ScenarioListResponse(BaseModel):
    """API response contract for a list of scenarios."""

    model_config = ConfigDict(frozen=True)

    symbol: str
    timeframe: str
    total_count: int
    top_scenario: ScenarioItem | None = None
    scenarios: list[ScenarioItem] = Field(default_factory=list)
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
