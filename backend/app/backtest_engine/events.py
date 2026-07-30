"""Immutable Event Contracts for Phase 3 Backtesting Engine."""

from datetime import datetime, timezone
from typing import Any, Literal
from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.shared.contracts.candle import Candle


def _validate_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None or dt.tzinfo.utcoffset(dt) != timezone.utc.utcoffset(dt):
        raise ValueError("Timestamp must be UTC-aware datetime")
    return dt


class MarketEvent(BaseModel):
    """Market price bar event emitted chronologically per candle."""

    model_config = ConfigDict(frozen=True)

    timestamp: datetime = Field(..., description="Candle open/close UTC timestamp")
    candle: Candle = Field(..., description="OHLCV Candle contract")

    @field_validator("timestamp")
    @classmethod
    def check_utc(cls, v: datetime) -> datetime:
        return _validate_utc(v)


class SignalEvent(BaseModel):
    """Strategy signal event generated from Phase 2 contract analysis."""

    model_config = ConfigDict(frozen=True)

    timestamp: datetime = Field(..., description="Signal generation UTC timestamp")
    symbol: str = Field(..., min_length=1, max_length=32)
    signal_type: Literal["LONG", "SHORT", "FLAT"] = Field(...)
    confidence: float = Field(..., ge=0.0, le=1.0)
    source_stage: str = Field(..., description="e.g. MARKET_STRUCTURE, SMART_MONEY, EVIDENCE, DECISION")
    payload: dict[str, Any] = Field(default_factory=dict)

    @field_validator("timestamp")
    @classmethod
    def check_utc(cls, v: datetime) -> datetime:
        return _validate_utc(v)


class OrderEvent(BaseModel):
    """Order submission event dispatched to execution simulator."""

    model_config = ConfigDict(frozen=True)

    order_id: str = Field(..., description="Unique order ID")
    timestamp: datetime = Field(..., description="Order creation UTC timestamp")
    symbol: str = Field(..., min_length=1, max_length=32)
    order_type: Literal["MARKET", "LIMIT", "STOP"] = Field(...)
    side: Literal["BUY", "SELL"] = Field(...)
    quantity: float = Field(..., gt=0.0)
    price: float | None = Field(default=None)
    stop_price: float | None = Field(default=None)

    @field_validator("timestamp")
    @classmethod
    def check_utc(cls, v: datetime) -> datetime:
        return _validate_utc(v)


class FillEvent(BaseModel):
    """Executed trade fill event returned by execution simulator (Bar t+1)."""

    model_config = ConfigDict(frozen=True)

    fill_id: str = Field(..., description="Unique fill ID")
    order_id: str = Field(..., description="Associated order ID")
    timestamp: datetime = Field(..., description="Fill execution UTC timestamp (t+1)")
    symbol: str = Field(..., min_length=1, max_length=32)
    side: Literal["BUY", "SELL"] = Field(...)
    quantity: float = Field(..., gt=0.0)
    fill_price: float = Field(..., gt=0.0)
    commission: float = Field(default=0.0, ge=0.0)
    slippage: float = Field(default=0.0, ge=0.0)

    @field_validator("timestamp")
    @classmethod
    def check_utc(cls, v: datetime) -> datetime:
        return _validate_utc(v)
