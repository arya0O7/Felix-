"""Shared Candle Data Contract.

Canonical Pydantic schema for candle data across all Hermes X engines.
"""

from __future__ import annotations

from datetime import datetime
from pydantic import BaseModel, ConfigDict, Field


class Candle(BaseModel):
    """OHLCV candle data — canonical contract across engines."""

    model_config = ConfigDict(frozen=True)

    symbol: str = Field(..., min_length=1, max_length=32, examples=["EURUSD"])
    timeframe: str = Field(..., min_length=2, max_length=8, examples=["M15"])
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float = Field(default=0.0)
    provider: str = Field(default="mt5", max_length=32)

    def is_valid_ohlc(self) -> bool:
        """Validate OHLC price relationships."""
        if self.high < max(self.open, self.close):
            return False
        if self.low > min(self.open, self.close):
            return False
        if any(p < 0 for p in (self.open, self.high, self.low, self.close)):
            return False
        return True
