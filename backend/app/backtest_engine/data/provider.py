"""Point-in-Time Data Provider and Query Contracts."""

from datetime import datetime, timezone
from typing import Protocol
from pydantic import BaseModel, ConfigDict, Field
from app.shared.contracts.candle import Candle
from app.backtest_engine.clock import ReadOnlyClock, LookAheadViolationError


class PointInTimeQuery(BaseModel):
    """Historical data query contract. Point-in-time timestamp is derived strictly from clock.now."""

    model_config = ConfigDict(frozen=True)

    symbol: str = Field(..., min_length=1, max_length=32)
    timeframe: str = Field(..., min_length=2, max_length=8)


class PointInTimeDataProvider(Protocol):
    """Protocol for historical point-in-time data access."""

    def get_candles(self, query: PointInTimeQuery, clock: ReadOnlyClock, limit: int = 200) -> list[Candle]:
        """Fetch historical candles up to clock.now.

        Raises:
            LookAheadViolationError: If any returned candle has timestamp > clock.now.
        """
        ...


class HistoricalDataProvider:
    """Concrete Point-in-Time Data Provider enforcing anti-look-ahead guards."""

    def __init__(self, candle_history: list[Candle]) -> None:
        self._history = sorted(candle_history, key=lambda c: c.timestamp)

    def get_candles(self, query: PointInTimeQuery, clock: ReadOnlyClock, limit: int = 200) -> list[Candle]:
        """Fetch candles for query.symbol and query.timeframe up to clock.now."""
        now = clock.now
        filtered = [
            c for c in self._history
            if c.symbol == query.symbol and c.timeframe == query.timeframe and c.timestamp <= now
        ]

        # Explicit Anti-Look-Ahead Guard Verification
        for c in filtered:
            if c.timestamp > now:
                raise LookAheadViolationError(
                    f"Look-Ahead Violation: Candle timestamp {c.timestamp} exceeds clock.now {now}"
                )

        return filtered[-limit:] if limit > 0 else filtered
