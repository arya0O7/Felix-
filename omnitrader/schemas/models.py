"""
OmniTrader Pydantic Schemas — Structured inter-module contracts.

Inspired by:
  - TradingAgents' Pydantic structured output schemas (ResearchPlan, TraderAction)
  - NautilusTrader's typed event payloads
  - Vibe-Trading's multi-asset data models
"""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict, List, Optional
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator, model_validator

from omnitrader.core.types import (
    AgentRole,
    AssetClass,
    ConfidenceLevel,
    Direction,
    EventType,
    MarketRegime,
    OrderType,
    PolicyDecision,
    PortfolioRating,
    confidence_to_level,
)


# ---------------------------------------------------------------------------
# LLM nullish coercion (from TradingAgents schemas.py)
# ---------------------------------------------------------------------------

_NULLISH = {"", "none", "n/a", "na", "null", "nil", "-", "tbd", "unknown"}


def _coerce_optional_float(value):
    """Coerce LLM placeholder strings to None for optional float fields."""
    if isinstance(value, str) and value.strip().lower() in _NULLISH:
        return None
    return value


# ---------------------------------------------------------------------------
# Market Data Schemas
# ---------------------------------------------------------------------------

class DataMetadata(BaseModel):
    """Provider and quality context attached to a market snapshot."""
    provider: str = ""
    fetched_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    latest_timestamp: Optional[datetime] = None
    timezone: str = "UTC"
    quality_score: float = Field(default=1.0, ge=0.0, le=1.0)
    stale: bool = False
    issues: List[str] = Field(default_factory=list)

class OHLCVBar(BaseModel):
    """Single OHLCV bar — the atomic unit of price data."""
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    ticker: str = ""

    @property
    def mid(self) -> float:
        return (self.high + self.low) / 2


class MarketSnapshot(BaseModel):
    """Complete market data snapshot for a ticker at a point in time."""
    ticker: str
    asset_class: AssetClass = AssetClass.EQUITY
    current_price: float
    prev_close: float
    day_change_pct: float = 0.0
    volume: float = 0.0
    avg_volume_20d: float = 0.0
    market_cap: Optional[float] = None
    pe_ratio: Optional[float] = None
    beta: Optional[float] = None
    high_52w: Optional[float] = None
    low_52w: Optional[float] = None
    bars: List[OHLCVBar] = Field(default_factory=list)
    fetched_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    data_metadata: DataMetadata = Field(default_factory=DataMetadata)


# ---------------------------------------------------------------------------
# Signal Schemas
# ---------------------------------------------------------------------------

class TradeSignal(BaseModel):
    """
    Trade signal — the output of the signal generator or strategy plugin.
    Decoupled from execution so multiple strategies can reuse the same signals.
    """
    id: str = Field(default_factory=lambda: uuid4().hex[:12])
    ticker: str
    direction: Direction
    confidence: float = Field(ge=0.0, le=1.0)
    source: str = ""                # Which strategy/indicator produced this
    entry_price: Optional[float] = None
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    quantity: Optional[int] = None
    order_type: OrderType = OrderType.MARKET
    reasoning: str = ""
    indicators: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.utcnow())

    @property
    def confidence_level(self) -> ConfidenceLevel:
        return confidence_to_level(self.confidence)


# ---------------------------------------------------------------------------
# Agent Output Schemas (TradingAgents-inspired)
# ---------------------------------------------------------------------------

class AgentOutput(BaseModel):
    """
    Structured output from any AI agent — adapted from TradingAgents'
    ResearchPlan / TraderProposal pattern with additional fields for
    the OmniTrader decision engine.
    """
    agent_role: AgentRole
    ticker: str
    direction: Direction = Direction.HOLD
    confidence: float = Field(ge=0.0, le=1.0, default=0.5)
    rating: PortfolioRating = PortfolioRating.HOLD
    analysis: str = ""              # Full natural-language analysis
    key_factors: List[str] = Field(default_factory=list)
    risks: List[str] = Field(default_factory=list)
    data_quality: float = Field(ge=0.0, le=1.0, default=1.0)
    regime: MarketRegime = MarketRegime.UNKNOWN
    metadata: Dict[str, Any] = Field(default_factory=dict)
    timestamp: datetime = Field(default_factory=lambda: datetime.utcnow())
    correlation_id: str = ""

    _coerce_confidence = field_validator("confidence", mode="before")(
        _coerce_optional_float
    )

    @property
    def confidence_level(self) -> ConfidenceLevel:
        return confidence_to_level(self.confidence)


# ---------------------------------------------------------------------------
# Decision Schemas
# ---------------------------------------------------------------------------

class TradeDecision(BaseModel):
    """
    Final trade decision from the Decision Engine — combines weighted
    agent outputs into an actionable recommendation with full explainability.
    """
    id: str = Field(default_factory=lambda: uuid4().hex[:12])
    ticker: str
    direction: Direction
    confidence: float = Field(ge=0.0, le=1.0)
    quantity: int = 0
    entry_price: Optional[float] = None
    stop_loss: Optional[float] = None
    take_profit: Optional[float] = None
    order_type: OrderType = OrderType.MARKET
    agent_votes: Dict[str, Direction] = Field(default_factory=dict)
    agent_confidences: Dict[str, float] = Field(default_factory=dict)
    reasoning: str = ""
    regime: MarketRegime = MarketRegime.UNKNOWN
    timestamp: datetime = Field(default_factory=lambda: datetime.utcnow())
    correlation_id: str = ""


# ---------------------------------------------------------------------------
# Policy Schemas
# ---------------------------------------------------------------------------

class PolicyResult(BaseModel):
    """Result of policy engine evaluation on a trade decision."""
    decision: PolicyDecision
    original_trade: TradeDecision
    modified_trade: Optional[TradeDecision] = None
    violations: List[str] = Field(default_factory=list)
    rules_evaluated: int = 0
    rules_passed: int = 0
    defer_until: Optional[datetime] = None
    explanation: str = ""
    # ``reason`` was used by the web UI before the API exposed the canonical
    # ``explanation`` field. Keep both names during the compatibility window.
    reason: str = ""

    @model_validator(mode="after")
    def sync_explanation_alias(self) -> "PolicyResult":
        """Keep API clients using either policy explanation name working."""
        if not self.explanation and self.reason:
            self.explanation = self.reason
        elif not self.reason and self.explanation:
            self.reason = self.explanation
        return self


class PolicyDryRunRequest(BaseModel):
    """Input for evaluating a proposed trade without execution side effects."""
    decision: TradeDecision
    context: Dict[str, Any] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Event Bus Schemas (NautilusTrader-inspired)
# ---------------------------------------------------------------------------

class Event(BaseModel):
    """Base event for the internal event bus."""
    id: str = Field(default_factory=lambda: uuid4().hex[:12])
    event_type: EventType
    payload: Dict[str, Any] = Field(default_factory=dict)
    source: str = ""
    correlation_id: str = ""
    timestamp: datetime = Field(default_factory=lambda: datetime.utcnow())


# ---------------------------------------------------------------------------
# Paper Trading Schemas
# ---------------------------------------------------------------------------

class PaperOrderStatus(str, Enum):
    """Lifecycle states used by the paper execution engine."""

    CREATED = "CREATED"
    SUBMITTED = "SUBMITTED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    CANCELED = "CANCELED"
    REJECTED = "REJECTED"


class PaperOrder(BaseModel):
    """A simulated order in the paper trading engine."""
    id: str = Field(default_factory=lambda: uuid4().hex[:12])
    client_order_id: Optional[str] = None
    ticker: str
    direction: Direction
    quantity: int
    price: float
    order_type: OrderType = OrderType.MARKET
    status: PaperOrderStatus = PaperOrderStatus.CREATED
    filled: bool = False
    fill_price: Optional[float] = None
    commission: float = 0.0
    pnl: Optional[float] = None
    created_at: datetime = Field(default_factory=lambda: datetime.utcnow())
    filled_at: Optional[datetime] = None
    decision_id: str = ""
    correlation_id: str = ""

    def model_post_init(self, __context: Any) -> None:
        """Keep legacy ``filled`` records consistent with the lifecycle field."""
        if self.status == PaperOrderStatus.FILLED:
            self.filled = True
        elif self.filled and self.status == PaperOrderStatus.CREATED:
            self.status = PaperOrderStatus.FILLED


class PortfolioState(BaseModel):
    """Current portfolio snapshot for the paper trading engine."""
    cash: float = 100_000.0
    positions: Dict[str, int] = Field(default_factory=dict)     # ticker → shares
    cost_basis: Dict[str, float] = Field(default_factory=dict)  # ticker → avg cost
    marks: Dict[str, float] = Field(default_factory=dict)        # ticker → last mark
    total_value: float = 100_000.0
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    trade_count: int = 0
    win_count: int = 0
    loss_count: int = 0
    updated_at: datetime = Field(default_factory=lambda: datetime.utcnow())

    @property
    def win_rate(self) -> float:
        if self.trade_count == 0:
            return 0.0
        return self.win_count / self.trade_count


# ---------------------------------------------------------------------------
# Memory / Journal Schemas (Hermes-inspired)
# ---------------------------------------------------------------------------

class JournalEntry(BaseModel):
    """
    Trade journal entry — Hermes-style persistent learning.
    Every decision is journaled for the agent's self-improvement loop.
    """
    id: str = Field(default_factory=lambda: uuid4().hex[:12])
    ticker: str
    direction: Direction
    confidence: float
    reasoning: str
    outcome: Optional[str] = None        # WIN | LOSS | PENDING
    pnl: Optional[float] = None
    lessons_learned: Optional[str] = None
    agent_outputs: Dict[str, Any] = Field(default_factory=dict)
    market_regime: MarketRegime = MarketRegime.UNKNOWN
    timestamp: datetime = Field(default_factory=lambda: datetime.utcnow())
    resolved_at: Optional[datetime] = None
