"""Decision Engine Shared Contracts.

Pydantic models for decision states, opportunity score breakdowns, policy
configurations, trade candidates, decision items, and API response contracts.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field


class DecisionState(str, Enum):
    """Possible outcomes produced by Decision Engine."""

    NO_ACTION = "NO_ACTION"
    WAIT = "WAIT"
    WATCH = "WATCH"
    PREPARE = "PREPARE"
    TRADE_CANDIDATE = "TRADE_CANDIDATE"
    INVALIDATED = "INVALIDATED"


class DecisionLifecycleStatus(str, Enum):
    """Lifecycle tracking states for a decision."""

    CREATED = "Created"
    UPDATED = "Updated"
    ESCALATED = "Escalated"
    WITHDRAWN = "Withdrawn"
    ARCHIVED = "Archived"


class OpportunityScoreBreakdown(BaseModel):
    """Detailed breakdown of opportunity score across 9 factors."""

    model_config = ConfigDict(frozen=True)

    evidence_quality_score: float = Field(..., ge=0.0, le=100.0)
    scenario_probability_score: float = Field(..., ge=0.0, le=100.0)
    market_structure_score: float = Field(..., ge=0.0, le=100.0)
    smart_money_score: float = Field(..., ge=0.0, le=100.0)
    market_regime_score: float = Field(..., ge=0.0, le=100.0)
    session_quality_score: float = Field(..., ge=0.0, le=100.0)
    volatility_score: float = Field(..., ge=0.0, le=100.0)
    timeframe_agreement_score: float = Field(..., ge=0.0, le=100.0)
    freshness_score: float = Field(..., ge=0.0, le=100.0)
    total_score: float = Field(..., ge=0.0, le=100.0)


class DecisionPolicyConfig(BaseModel):
    """Configurable decision policy rules."""

    model_config = ConfigDict(frozen=True)

    min_opportunity_score: float = Field(default=70.0, ge=0.0, le=100.0)
    min_scenario_probability: float = Field(default=0.55, ge=0.0, le=1.0)
    min_evidence_confidence: int = Field(default=65, ge=0, le=100)
    max_conflicting_evidence: int = Field(default=3, ge=0)
    max_scenario_age_hours: int = Field(default=12, ge=1)


class TradeCandidate(BaseModel):
    """Structured trade candidate object output by Decision Engine."""

    model_config = ConfigDict(frozen=True)

    candidate_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()), description="Candidate ID"
    )
    symbol: str = Field(..., description="Trading symbol")
    timeframe: str = Field(..., description="Candle timeframe")
    direction: str = Field(..., description="Trade direction (Bullish/Bearish)")
    scenario_title: str = Field(..., description="Selected scenario title")
    entry_zone: str = Field(..., description="Suggested entry dealing zone/POI")
    invalidation_price: float | None = Field(
        default=None, description="Invalidation price level"
    )
    target_price: float | None = Field(
        default=None, description="Primary profit target"
    )
    risk_reward_ratio: float | None = Field(
        default=None, description="Estimated R:R ratio"
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of candidate creation",
    )


class DecisionItem(BaseModel):
    """Central decision output object."""

    model_config = ConfigDict(frozen=True)

    decision_id: str = Field(
        default_factory=lambda: str(uuid.uuid4()), description="Unique decision ID"
    )
    symbol: str = Field(..., description="Trading symbol")
    timeframe: str = Field(..., description="Candle timeframe")
    status: DecisionState | str = Field(..., description="Decision state outcome")
    lifecycle_status: DecisionLifecycleStatus | str = Field(
        default=DecisionLifecycleStatus.CREATED, description="Lifecycle status"
    )
    selected_scenario: str | None = Field(
        default=None, description="Selected scenario title or ID"
    )
    opportunity_score: float = Field(
        ..., ge=0.0, le=100.0, description="Overall opportunity score (0-100)"
    )
    decision_confidence: int = Field(
        ..., ge=0, le=100, description="Decision confidence level (0-100)"
    )
    supporting_evidence_count: int = Field(
        default=0, description="Count of supporting evidence items"
    )
    conflicting_evidence_count: int = Field(
        default=0, description="Count of conflicting evidence items"
    )
    summary: str = Field(..., description="Executive decision summary")
    explanation: list[str] = Field(
        default_factory=list, description="Detailed list of explainable reasons"
    )
    rejected_scenarios: list[dict[str, Any]] = Field(
        default_factory=list, description="Rejected competing scenarios with reasons"
    )
    score_breakdown: OpportunityScoreBreakdown | None = Field(
        default=None, description="Detailed factor score breakdown"
    )
    trade_candidate: TradeCandidate | None = Field(
        default=None, description="Attached trade candidate if state is TRADE_CANDIDATE"
    )
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Timestamp of decision creation",
    )


class DecisionResponse(BaseModel):
    """API response contract for single decision."""

    model_config = ConfigDict(frozen=True)

    decision: DecisionItem
    policy_config: DecisionPolicyConfig = Field(default_factory=DecisionPolicyConfig)
    history_count: int = Field(default=1)


class DecisionListResponse(BaseModel):
    """API response contract for list of decisions."""

    model_config = ConfigDict(frozen=True)

    symbol: str
    timeframe: str
    total_count: int
    latest_decision: DecisionItem | None = None
    decisions: list[DecisionItem] = Field(default_factory=list)
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
