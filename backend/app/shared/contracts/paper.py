"""Shared Pydantic contracts for Phase 13 Paper Trading Engine & Feature Flags."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.core import clock


class OrderType(str, Enum):
    """Supported order types."""

    MARKET = "Market"
    BUY_LIMIT = "BuyLimit"
    SELL_LIMIT = "SellLimit"
    BUY_STOP = "BuyStop"
    SELL_STOP = "SellStop"
    STOP_LOSS = "StopLoss"
    TAKE_PROFIT = "TakeProfit"
    TRAILING_STOP = "TrailingStop"


class OrderStatus(str, Enum):
    """Order lifecycle status."""

    PENDING = "Pending"
    ACCEPTED = "Accepted"
    PARTIALLY_FILLED = "PartiallyFilled"
    FILLED = "Filled"
    CANCELLED = "Cancelled"
    REJECTED = "Rejected"
    EXPIRED = "Expired"
    CLOSED = "Closed"


class PositionSide(str, Enum):
    """Position side."""

    LONG = "Long"
    SHORT = "Short"


class PaperOrder(BaseModel):
    """Simulated order contract."""

    model_config = ConfigDict(frozen=True)

    order_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    strategy_id: str = Field(...)
    decision_id: str = Field(...)
    symbol: str = Field(...)
    order_type: OrderType | str = Field(...)
    side: PositionSide | str = Field(...)
    requested_price: float = Field(...)
    filled_price: float | None = Field(default=None)
    quantity_lots: float = Field(default=1.0, gt=0.0)
    filled_lots: float = Field(default=0.0, ge=0.0)
    stop_loss: float | None = Field(default=None)
    take_profit: float | None = Field(default=None)
    trailing_stop_pips: float | None = Field(default=None)
    status: OrderStatus | str = Field(default=OrderStatus.PENDING)
    slippage_pips: float = Field(default=0.0)
    commission_usd: float = Field(default=0.0)
    created_at: datetime = Field(default_factory=clock.now)
    updated_at: datetime = Field(default_factory=clock.now)


class PaperPosition(BaseModel):
    """Open or closed position contract."""

    model_config = ConfigDict(frozen=True)

    position_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    order_id: str = Field(...)
    strategy_id: str = Field(...)
    decision_id: str = Field(...)
    symbol: str = Field(...)
    side: PositionSide | str = Field(...)
    entry_price: float = Field(...)
    current_price: float = Field(...)
    exit_price: float | None = Field(default=None)
    quantity_lots: float = Field(default=1.0, gt=0.0)
    stop_loss: float | None = Field(default=None)
    take_profit: float | None = Field(default=None)
    unrealized_pnl_usd: float = Field(default=0.0)
    realized_pnl_usd: float = Field(default=0.0)
    margin_used_usd: float = Field(default=0.0)
    is_open: bool = Field(default=True)
    opened_at: datetime = Field(default_factory=clock.now)
    closed_at: datetime | None = Field(default=None)


class VirtualAccount(BaseModel):
    """Virtual account state contract."""

    model_config = ConfigDict(frozen=True)

    account_id: str = Field(default="paper-acc-1")
    starting_balance: float = Field(default=100000.0, gt=0.0)
    balance: float = Field(default=100000.0)
    equity: float = Field(default=100000.0)
    free_margin: float = Field(default=100000.0)
    margin_used: float = Field(default=0.0)
    margin_level_pct: float = Field(default=999.0)
    leverage: float = Field(default=100.0)
    drawdown_pct: float = Field(default=0.0)
    max_drawdown_pct: float = Field(default=0.0)
    daily_pnl_usd: float = Field(default=0.0)
    weekly_pnl_usd: float = Field(default=0.0)
    monthly_pnl_usd: float = Field(default=0.0)
    updated_at: datetime = Field(default_factory=clock.now)


class TradeJournalEntry(BaseModel):
    """Trade journal log entry."""

    model_config = ConfigDict(frozen=True)

    entry_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    position_id: str = Field(...)
    strategy_id: str = Field(...)
    decision_id: str = Field(...)
    symbol: str = Field(...)
    side: PositionSide | str = Field(...)
    entry_price: float = Field(...)
    exit_price: float = Field(...)
    pnl_usd: float = Field(...)
    pnl_r: float = Field(...)
    duration_hours: float = Field(...)
    max_adverse_excursion_pips: float = Field(default=0.0)
    max_favorable_excursion_pips: float = Field(default=0.0)
    risk_approval_id: str | None = Field(default=None)
    digital_twin_report_id: str | None = Field(default=None)
    closed_at: datetime = Field(default_factory=clock.now)


class PaperPerformanceMetrics(BaseModel):
    """Paper trading performance metrics summary."""

    model_config = ConfigDict(frozen=True)

    total_trades: int = Field(default=0, ge=0)
    winning_trades: int = Field(default=0, ge=0)
    losing_trades: int = Field(default=0, ge=0)
    win_rate: float = Field(default=0.0, ge=0.0, le=100.0)
    profit_factor: float = Field(default=0.0, ge=0.0)
    expectancy_r: float = Field(default=0.0)
    average_reward_risk: float = Field(default=0.0)
    sharpe_ratio: float = Field(default=0.0)
    sortino_ratio: float = Field(default=0.0)
    max_drawdown_pct: float = Field(default=0.0)
    consecutive_wins: int = Field(default=0, ge=0)
    consecutive_losses: int = Field(default=0, ge=0)


class FeatureFlag(BaseModel):
    """Feature flag definition for progressive rollout and engine version toggles."""

    model_config = ConfigDict(frozen=True)

    flag_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    name: str = Field(...)
    enabled: bool = Field(default=True)
    rollout_percentage: float = Field(default=100.0, ge=0.0, le=100.0)
    target_symbols: list[str] = Field(default_factory=list)
    description: str = Field(default="")
    updated_at: datetime = Field(default_factory=clock.now)


class PaperOrderListResponse(BaseModel):
    """API response for orders list."""

    model_config = ConfigDict(frozen=True)

    count: int = Field(..., ge=0)
    orders: list[PaperOrder] = Field(default_factory=list)


class PaperPositionListResponse(BaseModel):
    """API response for positions list."""

    model_config = ConfigDict(frozen=True)

    count: int = Field(..., ge=0)
    positions: list[PaperPosition] = Field(default_factory=list)


class TradeJournalListResponse(BaseModel):
    """API response for journal list."""

    model_config = ConfigDict(frozen=True)

    count: int = Field(..., ge=0)
    journal: list[TradeJournalEntry] = Field(default_factory=list)


class FeatureFlagListResponse(BaseModel):
    """API response for feature flags list."""

    model_config = ConfigDict(frozen=True)

    count: int = Field(..., ge=0)
    flags: list[FeatureFlag] = Field(default_factory=list)
