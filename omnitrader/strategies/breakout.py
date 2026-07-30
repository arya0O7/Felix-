"""Breakout strategy built from shared price and volatility signals."""

from __future__ import annotations

from datetime import datetime

import pandas as pd

from omnitrader.core.types import Direction
from omnitrader.schemas.models import TradeSignal

from .base import BaseStrategy


class BreakoutStrategy(BaseStrategy):
    """Enter on a current-bar range break; use volume/squeeze as confirmation."""

    required_signals = ("breakout_up", "breakout_down", "volume_spike", "bb_squeeze")

    @property
    def name(self) -> str:
        return "breakout"

    def _generate_latest(
        self,
        signals: pd.DataFrame,
        ticker: str,
        *,
        timestamp: datetime | None = None,
    ) -> TradeSignal:
        row = signals.iloc[-1]
        up = bool(row["breakout_up"])
        down = bool(row["breakout_down"])
        confirmation = bool(row["volume_spike"]) or bool(row["bb_squeeze"])

        if up and not down:
            return self._trade(
                signals,
                ticker,
                Direction.BUY,
                0.8 if confirmation else 0.65,
                reason="Upside range breakout" + (" with confirmation." if confirmation else "."),
                timestamp=timestamp,
            )
        if down and not up:
            return self._trade(
                signals,
                ticker,
                Direction.SELL,
                0.8 if confirmation else 0.65,
                reason="Downside range breakout" + (" with confirmation." if confirmation else "."),
                timestamp=timestamp,
            )
        return self._hold(
            signals,
            ticker,
            reason="No unambiguous range breakout on the latest bar.",
            timestamp=timestamp,
        )
