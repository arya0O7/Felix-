"""Risk Engine Shared Contracts.

Pydantic models for policy configurations, evaluator votes, approval objects, 
and necessary state required by the Institutional Risk Committee.
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
import uuid

from pydantic import BaseModel, ConfigDict, Field


class CommitteeVoteResult(str, Enum):
    """Possible vote outcomes from individual risk evaluators."""

    PASS = "PASS"
    FAIL = "FAIL"
    CONDITIONAL = "CONDITIONAL"
    VETO = "VETO"  # Absolute rejection


class RiskApprovalStatus(str, Enum):
    """Final output status from the Risk Committee."""

    APPROVED = "APPROVED"
    CONDITIONAL_APPROVAL = "CONDITIONAL_APPROVAL"
    REJECTED = "REJECTED"


class RiskPolicyConfig(BaseModel):
    """Configurable risk policy parameters."""

    model_config = ConfigDict(frozen=True)

    max_daily_loss_pct: float = Field(default=2.0, ge=0.0)
    max_weekly_loss_pct: float = Field(default=5.0, ge=0.0)
    max_monthly_loss_pct: float = Field(default=10.0, ge=0.0)
    max_account_exposure_pct: float = Field(default=10.0, ge=0.0)
    max_simultaneous_positions: int = Field(default=5, ge=1)
    max_position_risk_pct: float = Field(default=1.0, ge=0.0)
    min_reward_risk_ratio: float = Field(default=1.5, ge=0.0)
    max_spread_pips: float = Field(default=2.0, ge=0.0)
    max_slippage_pips: float = Field(default=1.0, ge=0.0)
    max_correlation: float = Field(default=0.7, ge=0.0, le=1.0)
    news_blackout_minutes_before: int = Field(default=30, ge=0)
    news_blackout_minutes_after: int = Field(default=30, ge=0)


class CommitteeVote(BaseModel):
    """A single vote from a specialized risk evaluator."""

    model_config = ConfigDict(frozen=True)

    committee: str = Field(..., description="Name of the evaluator (e.g. Volatility, Drawdown)")
    vote: CommitteeVoteResult = Field(..., description="Vote outcome")
    score: float = Field(..., ge=0.0, le=100.0, description="Risk confidence score (higher is safer)")
    reason: str = Field(..., description="Explanation of the vote")


class RiskApprovalObject(BaseModel):
    """The final structured approval/rejection from the Risk Committee."""

    model_config = ConfigDict(frozen=True)

    approval_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    trade_candidate_id: str = Field(...)
    symbol: str = Field(...)
    status: RiskApprovalStatus = Field(...)
    overall_risk_score: float = Field(..., ge=0.0, le=100.0)
    approved_position_size: float = Field(default=0.0, ge=0.0)
    maximum_allowed_risk: float = Field(..., ge=0.0)
    committee_votes: list[CommitteeVote] = Field(default_factory=list)
    conditions: list[str] = Field(default_factory=list)
    summary: str = Field(...)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class AccountState(BaseModel):
    """Current state of the trading account."""

    model_config = ConfigDict(frozen=True)
    
    balance: float = Field(..., description="Closed account balance")
    equity: float = Field(..., description="Floating account equity")
    used_margin: float = Field(default=0.0)
    free_margin: float = Field(...)
    daily_drawdown_pct: float = Field(default=0.0)
    weekly_drawdown_pct: float = Field(default=0.0)
    monthly_drawdown_pct: float = Field(default=0.0)


class ActivePosition(BaseModel):
    """A currently open position."""
    
    model_config = ConfigDict(frozen=True)

    symbol: str = Field(...)
    direction: str = Field(...)
    position_size: float = Field(...)
    entry_price: float = Field(...)
    current_price: float = Field(...)
    stop_loss: float | None = Field(default=None)
    floating_pnl: float = Field(default=0.0)
    risk_pct: float = Field(default=0.0, description="Capital at risk %")


class PortfolioState(BaseModel):
    """Current state of the portfolio."""

    model_config = ConfigDict(frozen=True)

    active_positions: list[ActivePosition] = Field(default_factory=list)
    total_exposure_pct: float = Field(default=0.0)


class ExecutionState(BaseModel):
    """Current state of execution/broker environment."""

    model_config = ConfigDict(frozen=True)
    
    broker_available: bool = Field(default=True)
    latency_ms: float = Field(default=50.0)
    current_spread_pips: float = Field(default=1.0)
    is_news_blackout: bool = Field(default=False)
