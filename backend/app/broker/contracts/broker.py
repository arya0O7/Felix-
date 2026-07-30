"""Broker Pydantic contracts (Phase 21)."""

from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class ConnectionState(str, Enum):
    INITIALIZING = "initializing"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    RECONNECTING = "reconnecting"
    AUTH_FAILED = "authentication_failed"
    DISCONNECTED = "disconnected"


class BrokerConfig(BaseModel):
    model_config = ConfigDict(frozen=True)
    login: int
    password: str
    server: str
    path: str | None = None
    timeout_ms: int = 60000
    reconnect_interval_ms: int = 5000
    mode: str = "demo"


class BrokerSymbol(BaseModel):
    model_config = ConfigDict(frozen=True)
    name: str
    contract_size: int = 100000
    digits: int = 5
    tick_size: float = 0.00001
    point_value: float = 1.0
    volume_min: float = 0.01
    volume_max: float = 100.0
    volume_step: float = 0.01
    freeze_level: int = 0
    stop_level: int = 0
    trade_mode: str = "full"
    trade_excecution: str = "request"
    spread_raw: float = 0.0
    spread_average: float = 0.0
    sessions: dict[str, Any] = Field(default_factory=dict)


class BrokerTick(BaseModel):
    model_config = ConfigDict(frozen=True)
    symbol: str
    bid: float
    ask: float
    last: float
    volume: float
    timestamp: datetime


class BrokerOrderRequest(BaseModel):
    model_config = ConfigDict(frozen=True)
    symbol: str
    order_type: str  # buy, sell, buy_limit, sell_limit, buy_stop, sell_stop
    volume: float
    price: float | None = None
    stop_loss: float | None = None
    take_profit: float | None = None
    comment: str | None = None
    magic: int | None = None
    expiration: datetime | None = None


class BrokerOrderResult(BaseModel):
    model_config = ConfigDict(frozen=True)
    ticket: int
    order_id: str
    symbol: str
    order_type: str
    volume: float
    price: float
    stop_loss: float | None
    take_profit: float | None
    status: str
    error: str | None = None
    timestamp: datetime


class BrokerPosition(BaseModel):
    model_config = ConfigDict(frozen=True)
    ticket: int
    symbol: str
    side: str
    volume: float
    price_open: float
    price_current: float
    stop_loss: float | None = None
    take_profit: float | None = None
    profit: float
    swap: float = 0.0
    commission: float = 0.0
    open_time: datetime
    comment: str | None = None
    magic: int = 0


class BrokerAccountInfo(BaseModel):
    model_config = ConfigDict(frozen=True)
    login: int
    server: str
    balance: float
    equity: float
    margin: float
    margin_free: float
    margin_level: float
    profit: float
    currency: str = "USD"
    leverage: int = 100
    name: str = ""
    is_demo: bool = True


class BrokerHealth(BaseModel):
    model_config = ConfigDict(frozen=True)
    state: ConnectionState
    connected_at: datetime | None = None
    uptime_seconds: float = 0.0
    reconnect_count: int = 0
    last_error: str | None = None
    tick_latency_ms: float | None = None
    order_latency_ms: float | None = None
    sync_delay_ms: float | None = None
    symbols_available: int = 0


class BrokerMetrics(BaseModel):
    model_config = ConfigDict(frozen=True)
    connection_state: str
    uptime_hours: float
    reconnect_count: int
    total_orders: int
    successful_orders: int
    failed_orders: int
    tick_count: int
    last_tick_at: datetime | None = None
    avg_spread: float = 0.0
