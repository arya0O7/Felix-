"""Risk Engine ORM Models.

SQLAlchemy models for persisting risk policies, committee votes, and final approvals.
"""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class RiskPolicyTable(Base):
    """Persists configurable risk policy rules."""

    __tablename__ = "risk_policies"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    
    max_daily_loss_pct: Mapped[float] = mapped_column(Float, default=2.0)
    max_weekly_loss_pct: Mapped[float] = mapped_column(Float, default=5.0)
    max_monthly_loss_pct: Mapped[float] = mapped_column(Float, default=10.0)
    max_account_exposure_pct: Mapped[float] = mapped_column(Float, default=10.0)
    max_simultaneous_positions: Mapped[int] = mapped_column(Integer, default=5)
    max_position_risk_pct: Mapped[float] = mapped_column(Float, default=1.0)
    min_reward_risk_ratio: Mapped[float] = mapped_column(Float, default=1.5)
    max_spread_pips: Mapped[float] = mapped_column(Float, default=2.0)
    max_slippage_pips: Mapped[float] = mapped_column(Float, default=1.0)
    max_correlation: Mapped[float] = mapped_column(Float, default=0.7)
    news_blackout_minutes_before: Mapped[int] = mapped_column(Integer, default=30)
    news_blackout_minutes_after: Mapped[int] = mapped_column(Integer, default=30)

    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )


class RiskApprovalTable(Base):
    """Audit log of all trade candidate evaluations by the Risk Committee."""

    __tablename__ = "risk_approvals"

    approval_id: Mapped[str] = mapped_column(String, primary_key=True, index=True)
    trade_candidate_id: Mapped[str] = mapped_column(String, index=True)
    symbol: Mapped[str] = mapped_column(String, index=True)
    status: Mapped[str] = mapped_column(String, index=True)  # APPROVED, REJECTED, CONDITIONAL
    
    overall_risk_score: Mapped[float] = mapped_column(Float)
    approved_position_size: Mapped[float] = mapped_column(Float)
    maximum_allowed_risk: Mapped[float] = mapped_column(Float)
    
    conditions: Mapped[list[str]] = mapped_column(JSON)
    summary: Mapped[str] = mapped_column(Text)
    
    timestamp: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), index=True
    )

    # Relationship to individual committee votes
    votes: Mapped[list["CommitteeVoteTable"]] = relationship(
        "CommitteeVoteTable", back_populates="approval", cascade="all, delete-orphan"
    )


class CommitteeVoteTable(Base):
    """Individual vote from a specialized risk evaluator."""

    __tablename__ = "committee_votes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    approval_id: Mapped[str] = mapped_column(
        String, ForeignKey("risk_approvals.approval_id", ondelete="CASCADE"), index=True
    )
    
    committee: Mapped[str] = mapped_column(String, index=True)  # Volatility, Drawdown, etc.
    vote: Mapped[str] = mapped_column(String, index=True)       # PASS, FAIL, VETO
    score: Mapped[float] = mapped_column(Float)
    reason: Mapped[str] = mapped_column(Text)

    approval: Mapped["RiskApprovalTable"] = relationship(
        "RiskApprovalTable", back_populates="votes"
    )
