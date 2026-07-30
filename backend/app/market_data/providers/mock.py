"""Mock provider for testing.

Provides a fake provider that generates deterministic candle data without
requiring MT5 or any external connection. Used extensively in unit tests.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone

from app.market_data.providers.base import BaseProvider
from app.market_data.schemas import Candle, SymbolInfo


class MockProvider(BaseProvider):
    """Deterministic mock provider for testing the full pipeline.

    Generates realistic-looking OHLCV data based on a sine wave pattern
    with configurable parameters. Ensures tests are fast and deterministic.
    """

    def __init__(
        self,
        base_price: float = 1.1000,
        amplitude: float = 0.0050,
        period_minutes: int = 60,
    ) -> None:
        self._base_price = base_price
        self._amplitude = amplitude
        self._period_minutes = period_minutes
        self._connected = False
        self._symbols: list[SymbolInfo] = [
            SymbolInfo(
                name="EURUSD",
                description="Euro vs US Dollar",
                category="Forex",
                digits=5,
                point=0.00001,
                contract_size=100000,
            ),
            SymbolInfo(
                name="GBPUSD",
                description="British Pound vs US Dollar",
                category="Forex",
                digits=5,
                point=0.00001,
                contract_size=100000,
            ),
            SymbolInfo(
                name="XAUUSD",
                description="Gold vs US Dollar",
                category="Metals",
                digits=2,
                point=0.01,
                contract_size=100,
            ),
        ]

    @property
    def name(self) -> str:
        return "mock"

    async def connect(self) -> None:
        self._connected = True

    async def disconnect(self) -> None:
        self._connected = False

    async def is_connected(self) -> bool:
        return self._connected

    async def get_symbols(self) -> list[SymbolInfo]:
        if not self._connected:
            return []
        return self._symbols

    async def get_symbol_info(self, symbol: str) -> SymbolInfo | None:
        if not self._connected:
            return None
        for s in self._symbols:
            if s.name == symbol:
                return s
        return None

    async def get_historical_candles(
        self,
        symbol: str,
        timeframe: str,
        start: datetime,
        end: datetime,
    ) -> list[Candle]:
        if not self._connected:
            return []

        timeframe_seconds = self._timeframe_to_seconds(timeframe)
        candles: list[Candle] = []
        current = start
        index = 0

        while current <= end:
            price = self._generate_price(current, index)
            candle = Candle(
                symbol=symbol,
                timeframe=timeframe,
                timestamp=current,
                open=round(price - self._amplitude * 0.3, 5),
                high=round(price + self._amplitude * 0.5, 5),
                low=round(price - self._amplitude * 0.5, 5),
                close=round(price + self._amplitude * 0.2, 5),
                volume=round(abs(math.sin(index * 0.1)) * 1000 + 100, 2),
                provider="mock",
            )
            candles.append(candle)
            current += timedelta(seconds=timeframe_seconds)
            index += 1

        return candles

    async def get_latest_candle(
        self, symbol: str, timeframe: str
    ) -> Candle | None:
        if not self._connected:
            return None
        now = datetime.now(timezone.utc)
        candles = await self.get_historical_candles(symbol, timeframe, now, now)
        return candles[0] if candles else None

    def _generate_price(self, timestamp: datetime, index: int) -> float:
        """Generate a deterministic price using a sine wave."""
        phase = (2 * math.pi * index) / max(self._period_minutes, 1)
        return self._base_price + self._amplitude * math.sin(phase)

    @staticmethod
    def _timeframe_to_seconds(timeframe: str) -> int:
        mapping = {
            "M1": 60, "M5": 300, "M15": 900, "M30": 1800,
            "H1": 3600, "H4": 14400, "D1": 86400,
            "W1": 604800, "MN1": 2592000,
        }
        return mapping.get(timeframe, 900)
