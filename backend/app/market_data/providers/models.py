"""MT5-specific data models.

These models represent raw data structures returned by the MetaTrader 5
Python API before conversion to our canonical Pydantic schemas.
"""

from dataclasses import dataclass
from datetime import datetime


@dataclass
class MT5Symbol:
    """Raw symbol data from MT5's symbol_info() function."""

    name: str
    description: str
    path: str
    category: str
    exchange: str
    digits: int
    point: float
    trade_contract_size: float
    volume_min: float
    volume_max: float
    volume_step: float
    spread: float
    trade_time_mode: int
    trade_start: str | None = None
    trade_stop: str | None = None


@dataclass
class MT5Bar:
    """Raw OHLCV bar from MT5's copy_rates_from_pos() or copy_rates_range().

    MT5 returns bars as tuples: (time, open, high, low, close, tick_volume,
    spread, real_volume). We unpack them into named fields for clarity.
    """

    time: datetime
    open: float
    high: float
    low: float
    close: float
    tick_volume: float
    spread: float
    real_volume: float
