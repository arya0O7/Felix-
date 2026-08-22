"""Market Structure Service — Facade Service Layer.

Provides high-level methods for market structure analysis and API query handlers,
integrating MarketStructureEngine and MarketStructureRepository with contextvars.
"""

from __future__ import annotations

import contextvars
import logging
from collections.abc import Sequence
from typing import Any

from app.events.bus import EventBus
from app.market_structure.engine import MarketStructureEngine
from app.market_structure.events import (
    MarketStructureEventHandler,
    MarketStructureEventPublisher,
)
from app.market_structure.repository import MarketStructureRepository
from app.shared.contracts.candle import Candle
from app.shared.contracts.structure import (
    MultiTimeframeStructure,
    StructureAnalysis,
)

logger = logging.getLogger(__name__)

_repository_var: contextvars.ContextVar[MarketStructureRepository | None] = (
    contextvars.ContextVar("structure_repository", default=None)
)


class MarketStructureService:
    """Unified Facade service for Market Structure operations."""

    def __init__(self, event_bus: EventBus) -> None:
        self._event_bus = event_bus
        self._engine = MarketStructureEngine()
        self._publisher = MarketStructureEventPublisher(event_bus)
        self._handler = MarketStructureEventHandler(self._engine, self._publisher)

        # Subscribe handler to market_data.new_candle
        self._event_bus.subscribe(
            "market_data.new_candle", self._handler.handle_new_candle
        )

    @property
    def repository(self) -> MarketStructureRepository | None:
        """Get request-scoped repository."""
        return _repository_var.get()

    def set_repository(self, repository: MarketStructureRepository) -> None:
        """Set request-scoped repository."""
        _repository_var.set(repository)

    def analyze_candles(self, candles: Sequence[Candle]) -> StructureAnalysis:
        """Analyze a sequence of candles using the engine."""
        return self._engine.analyze(candles)

    async def get_latest_structure(
        self, symbol: str, timeframe: str
    ) -> StructureAnalysis | None:
        """Get the latest structure snapshot from DB or in-memory buffer."""
        if self.repository is not None:
            snapshot = await self.repository.get_latest_snapshot(symbol, timeframe)
            if snapshot is not None:
                return snapshot

        # Fallback to buffer analysis if buffer exists
        key = (symbol, timeframe)
        buf = self._engine._buffers.get(key)
        if buf:
            return self._engine.analyze(buf)
        return None

    async def get_structure_history(
        self, symbol: str, timeframe: str, limit: int = 100
    ) -> list[StructureAnalysis]:
        """Get historical structure snapshots from database."""
        if self.repository is None:
            return []
        return await self.repository.get_snapshot_history(
            symbol, timeframe, limit=limit
        )

    async def get_symbol_structure(
        self, symbol: str, timeframes: list[str] | None = None
    ) -> MultiTimeframeStructure | None:
        """Get multi-timeframe structure for a given symbol."""
        tfs = timeframes or ["M1", "M5", "M15", "M30", "H1", "H4", "D1", "W1"]
        candles_by_tf: dict[str, Sequence[Candle]] = {}

        for tf in tfs:
            key = (symbol, tf)
            buf = self._engine._buffers.get(key)
            if buf:
                candles_by_tf[tf] = buf

        if not candles_by_tf:
            # Generate fallback analysis if no live buffer exists
            return None

        return self._engine.analyze_multi_timeframe(candles_by_tf)

    async def get_symbol_trend(self, symbol: str) -> dict[str, Any]:
        """Get summary trend state for a symbol across timeframes."""
        multi_tf = await self.get_symbol_structure(symbol)
        if multi_tf is None:
            return {
                "symbol": symbol,
                "dominant_trend": "Neutral",
                "overall_confidence": 0,
                "timeframes": {},
            }

        tf_trends = {
            tf: analysis.trend for tf, analysis in multi_tf.timeframes.items()
        }
        return {
            "symbol": symbol,
            "dominant_trend": multi_tf.dominant_trend,
            "overall_confidence": multi_tf.overall_confidence,
            "timeframes": tf_trends,
        }
