"""Momentum strategy built from shared signal columns."""

from __future__ import annotations

from datetime import datetime

import pandas as pd

from omnitrader.core.types import Direction
from omnitrader.schemas.models import TradeSignal

from .base import BaseStrategy


class MomentumStrategy(BaseStrategy):
    """Trade MACD momentum when at least one independent confirmation agrees."""

    required_signals = (
        "rsi_oversold",
        "rsi_overbought",
        "macd_bullish_cross",
        "macd_bearish_cross",
        "volume_spike",
        "golden_cross",
        "death_cross",
    )

    @property
    def name(self) -> str:
        return "momentum"

    def _generate_latest(
        self,
        signals: pd.DataFrame,
        ticker: str,
        *,
        timestamp: datetime | None = None,
    ) -> TradeSignal:
        row = signals.iloc[-1]
        bullish = [
            name
            for name in ("macd_bullish_cross", "rsi_oversold", "volume_spike", "golden_cross")
            if bool(row[name])
        ]
        bearish = [
            name
            for name in ("macd_bearish_cross", "rsi_overbought", "volume_spike", "death_cross")
            if bool(row[name])
        ]

        if len(bullish) >= 2 and len(bullish) > len(bearish):
            return self._trade(
                signals,
                ticker,
                Direction.BUY,
                0.55 + 0.1 * min(len(bullish), 4),
                reason=f"Bullish momentum confirmations: {', '.join(bullish)}.",
                timestamp=timestamp,
            )
        if len(bearish) >= 2 and len(bearish) > len(bullish):
            return self._trade(
                signals,
                ticker,
                Direction.SELL,
                0.55 + 0.1 * min(len(bearish), 4),
                reason=f"Bearish momentum confirmations: {', '.join(bearish)}.",
                timestamp=timestamp,
            )
        return self._hold(
            signals,
            ticker,
            reason="Momentum confirmations are mixed or insufficient.",
            timestamp=timestamp,
        )
