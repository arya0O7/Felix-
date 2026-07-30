"""Public Pydantic schemas for market data.

These schemas define the data contracts between the market data service
and all consumers (API, events, downstream engines).

Architectural decision: We maintain a strict separation between Pydantic
schemas (public contracts) and ORM models (database internals). This means:
  - Schemas never import SQLAlchemy models
  - ORM models never import Pydantic schemas
  - Conversion happens explicitly in the repository/service layer
  This allows us to change the database schema without affecting the API,
  and vice versa.
"""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class Candle(BaseModel):
    """OHLCV candle data — the fundamental data unit of the system.

    This is the canonical representation used across all engines.
    Every module that processes candle data uses this schema.
    """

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
        """Validate OHLC price relationships.

        Rules:
          - high >= max(open, close)
          - low <= min(open, close)
          - All prices >= 0
        """
        if self.high < max(self.open, self.close):
            return False
        if self.low > min(self.open, self.close):
            return False
        if any(p < 0 for p in (self.open, self.high, self.low, self.close)):
            return False
        return True


class SymbolInfo(BaseModel):
    """Metadata about a trading symbol from the provider.

    Carries all information needed to display and trade a symbol,
    independent of which provider supplies it.
    """

    model_config = ConfigDict(frozen=True)

    name: str = Field(..., min_length=1, max_length=32)
    description: str = Field(default="", max_length=256)
    category: str = Field(default="", max_length=64)
    exchange: str = Field(default="", max_length=64)
    digits: int = Field(default=5)
    point: float = Field(default=0.00001, gt=0)
    contract_size: float = Field(default=100000.0, gt=0)
    min_volume: float = Field(default=0.01, gt=0)
    max_volume: float = Field(default=100000.0, gt=0)
    volume_step: float = Field(default=0.01, gt=0)
    spread: float = Field(default=0.0, ge=0)
    time_open: str | None = Field(default=None, max_length=32)
    time_close: str | None = Field(default=None, max_length=32)


class DownloadRequest(BaseModel):
    """Request to download historical candle data."""

    model_config = ConfigDict(frozen=True)

    symbol: str = Field(..., min_length=1, max_length=32)
    timeframe: str = Field(..., min_length=2, max_length=8)
    start: datetime
    end: datetime
    provider: str = Field(default="mt5", max_length=32)


class DownloadResult(BaseModel):
    """Result of a historical data download operation."""

    model_config = ConfigDict(frozen=True)

    symbol: str
    timeframe: str
    candles_downloaded: int = Field(ge=0)
    candles_stored: int = Field(ge=0)
    gaps_found: int = Field(ge=0)
    start: datetime
    end: datetime
    provider: str


class StreamSubscription(BaseModel):
    """Request to subscribe to live candle updates for a symbol."""

    model_config = ConfigDict(frozen=True)

    symbol: str = Field(..., min_length=1, max_length=32)
    timeframe: str = Field(..., min_length=2, max_length=8)
    provider: str = Field(default="mt5", max_length=32)


class ProviderStatus(BaseModel):
    """Current status of a data provider connection."""

    model_config = ConfigDict(frozen=True)

    provider: str
    connected: bool
    last_heartbeat: datetime | None = None
    symbols_available: int = Field(default=0, ge=0)
    error: str | None = None


class CandleQuery(BaseModel):
    """Query parameters for fetching candles."""

    model_config = ConfigDict(frozen=True)

    symbol: str = Field(..., min_length=1, max_length=32)
    timeframe: str = Field(..., min_length=2, max_length=8)
    start: datetime | None = None
    end: datetime | None = None
    limit: int = Field(default=1000, ge=1, le=50000)
    order: Literal["asc", "desc"] = "desc"
