"""Shared Pydantic contracts for Phase 14 MT5 Execution Engine."""

from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any
import uuid

from pydantic import BaseModel, ConfigDict, Field

from app.core import clock


class BrokerType(str, Enum):
    """Supported broker types."""

    MT5 = "MT5"
    PAPER = "Paper"
    IBKR = "InteractiveBrokers"
    OANDA = "OANDA"
    BINANCE = "Binance"
    BYBIT = "Bybit"


class ExecutionOrderStatus(str, Enum):
    """Execution order status."""

    SUBMITTED = "Submitted"
    FILLED = "Filled"
    PARTIALLY_FILLED = "PartiallyFilled"
    REJECTED = "Rejected"
    CANCELLED = "Cancelled"
    EXPIRED = "Expired"
    FAILED = "Failed"


class ExecutionOrder(BaseModel):
    """Execution engine order contract."""

    model_config = ConfigDict(frozen=True)

    order_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    idempotency_key: str = Field(...)
    broker_type: BrokerType | str = Field(default=BrokerType.MT5)
    broker_ticket: int | None = Field(default=None)
    strategy_id: str = Field(...)
    decision_id: str = Field(...)
    symbol: str = Field(...)
    side: str = Field(...)  # Long / Short
    order_type: str = Field(...)  # Market / BuyLimit / etc.
    requested_price: float = Field(...)
    filled_price: float | None = Field(default=None)
    quantity_lots: float = Field(default=1.0, gt=0.0)
    stop_loss: float | None = Field(default=None)
    take_profit: float | None = Field(default=None)
    status: ExecutionOrderStatus | str = Field(default=ExecutionOrderStatus.SUBMITTED)
    retry_count: int = Field(default=0, ge=0)
    error_message: str | None = Field(default=None)
    created_at: datetime = Field(default_factory=clock.now)
    updated_at: datetime = Field(default_factory=clock.now)


class ExecutionPosition(BaseModel):
    """Active broker position contract."""

    model_config = ConfigDict(frozen=True)

    position_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    broker_ticket: int = Field(...)
    broker_type: BrokerType | str = Field(default=BrokerType.MT5)
    order_id: str = Field(...)
    symbol: str = Field(...)
    side: str = Field(...)
    entry_price: float = Field(...)
    current_price: float = Field(...)
    quantity_lots: float = Field(default=1.0, gt=0.0)
    stop_loss: float | None = Field(default=None)
    take_profit: float | None = Field(default=None)
    unrealized_pnl_usd: float = Field(default=0.0)
    is_open: bool = Field(default=True)
    opened_at: datetime = Field(default_factory=clock.now)
    closed_at: datetime | None = Field(default=None)


class BrokerAccountStatus(BaseModel):
    """Live broker account status."""

    model_config = ConfigDict(frozen=True)

    broker_type: BrokerType | str = Field(default=BrokerType.MT5)
    connected: bool = Field(default=True)
    account_number: str = Field(default="MT5-DEMO-1001")
    balance: float = Field(default=100000.0)
    equity: float = Field(default=100000.0)
    free_margin: float = Field(default=100000.0)
    margin_used: float = Field(default=0.0)
    leverage: float = Field(default=100.0)
    open_positions_count: int = Field(default=0, ge=0)
    pending_orders_count: int = Field(default=0, ge=0)
    updated_at: datetime = Field(default_factory=clock.now)


class ExecutionMetrics(BaseModel):
    """Execution engine metrics."""

    model_config = ConfigDict(frozen=True)

    total_orders: int = Field(default=0, ge=0)
    successful_orders: int = Field(default=0, ge=0)
    rejected_orders: int = Field(default=0, ge=0)
    success_rate_pct: float = Field(default=100.0)
    average_order_latency_ms: float = Field(default=15.2)
    average_fill_latency_ms: float = Field(default=45.8)
    average_slippage_pips: float = Field(default=0.3)
    total_retries: int = Field(default=0, ge=0)


class ResyncResponse(BaseModel):
    """Response from position resynchronization and reconciliation."""

    model_config = ConfigDict(frozen=True)

    status: str = Field(default="Synchronized")
    broker_positions_count: int = Field(..., ge=0)
    local_positions_count: int = Field(..., ge=0)
    mismatches_detected: int = Field(default=0, ge=0)
    reconciled_at: datetime = Field(default_factory=clock.now)


class ExecutionOrderListResponse(BaseModel):
    """API response for execution orders list."""

    model_config = ConfigDict(frozen=True)

    count: int = Field(..., ge=0)
    orders: list[ExecutionOrder] = Field(default_factory=list)


class ExecutionPositionListResponse(BaseModel):
    """API response for execution positions list."""

    model_config = ConfigDict(frozen=True)

    count: int = Field(..., ge=0)
    positions: list[ExecutionPosition] = Field(default_factory=list)
