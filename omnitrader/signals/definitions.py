"""Reusable, point-in-time signal definitions.

Signal rules deliberately operate on an already enriched indicator frame.  A
rule may inspect the current row and history up to that row, but never a
future row.  This keeps the signal layer independent from both strategies and
execution.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Tuple

import pandas as pd

from omnitrader.core.types import Direction


SignalRule = Callable[[pd.DataFrame], pd.Series]


@dataclass(frozen=True)
class SignalDefinition:
    """Typed description of one reusable signal rule."""

    name: str
    required_columns: Tuple[str, ...]
    direction: Direction
    rule: SignalRule
    description: str = ""

    def evaluate(self, indicators: pd.DataFrame) -> pd.Series:
        """Evaluate the rule and return an index-aligned boolean series."""
        missing = [column for column in self.required_columns if column not in indicators]
        if missing:
            missing_columns = ", ".join(missing)
            raise ValueError(f"Signal '{self.name}' requires columns: {missing_columns}")

        result = self.rule(indicators)
        if not isinstance(result, pd.Series):
            raise TypeError(f"Signal '{self.name}' rule must return a pandas Series")
        if not result.index.equals(indicators.index):
            result = result.reindex(indicators.index)
        return result.fillna(False).astype(bool)


def default_signal_definitions(
    *,
    rsi_oversold: float = 30.0,
    rsi_overbought: float = 70.0,
    volume_spike_ratio: float = 1.5,
    breakout_period: int = 20,
) -> Tuple[SignalDefinition, ...]:
    """Return the standard signal vocabulary used by bundled strategies.

    Rolling breakout levels and volume baselines are shifted by one bar.  A
    breakout therefore compares the current close with information available
    before that close, and a volume spike is measured against prior volume.
    """
    if breakout_period < 2:
        raise ValueError("breakout_period must be at least 2")

    def crossed_above(left: str, right: str) -> SignalRule:
        def rule(frame: pd.DataFrame) -> pd.Series:
            return (frame[left] > frame[right]) & (
                frame[left].shift(1) <= frame[right].shift(1)
            )

        return rule

    def crossed_below(left: str, right: str) -> SignalRule:
        def rule(frame: pd.DataFrame) -> pd.Series:
            return (frame[left] < frame[right]) & (
                frame[left].shift(1) >= frame[right].shift(1)
            )

        return rule

    return (
        SignalDefinition(
            name="rsi_oversold",
            required_columns=("rsi_14",),
            direction=Direction.BUY,
            rule=lambda frame: frame["rsi_14"] < rsi_oversold,
            description="RSI is below the configured oversold threshold.",
        ),
        SignalDefinition(
            name="rsi_overbought",
            required_columns=("rsi_14",),
            direction=Direction.SELL,
            rule=lambda frame: frame["rsi_14"] > rsi_overbought,
            description="RSI is above the configured overbought threshold.",
        ),
        SignalDefinition(
            name="macd_bullish_cross",
            required_columns=("macd", "macd_signal"),
            direction=Direction.BUY,
            rule=crossed_above("macd", "macd_signal"),
            description="MACD crosses above its signal line.",
        ),
        SignalDefinition(
            name="macd_bearish_cross",
            required_columns=("macd", "macd_signal"),
            direction=Direction.SELL,
            rule=crossed_below("macd", "macd_signal"),
            description="MACD crosses below its signal line.",
        ),
        SignalDefinition(
            name="volume_spike",
            required_columns=("volume_ratio",),
            direction=Direction.BUY,
            rule=lambda frame: frame["volume_ratio"] >= volume_spike_ratio,
            description="Current volume is elevated versus the prior baseline.",
        ),
        SignalDefinition(
            name="golden_cross",
            required_columns=("sma_50", "sma_200"),
            direction=Direction.BUY,
            rule=crossed_above("sma_50", "sma_200"),
            description="The 50-period SMA crosses above the 200-period SMA.",
        ),
        SignalDefinition(
            name="death_cross",
            required_columns=("sma_50", "sma_200"),
            direction=Direction.SELL,
            rule=crossed_below("sma_50", "sma_200"),
            description="The 50-period SMA crosses below the 200-period SMA.",
        ),
        SignalDefinition(
            name="bb_squeeze",
            required_columns=("bb_width",),
            direction=Direction.HOLD,
            rule=lambda frame: frame["bb_width"]
            <= frame["bb_width"].rolling(breakout_period).median().shift(1),
            description="Band width is below its prior rolling median.",
        ),
        SignalDefinition(
            name="breakout_up",
            required_columns=("close", "high"),
            direction=Direction.BUY,
            rule=lambda frame: frame["close"]
            > frame["high"].rolling(breakout_period).max().shift(1),
            description="Close exceeds the prior rolling high.",
        ),
        SignalDefinition(
            name="breakout_down",
            required_columns=("close", "low"),
            direction=Direction.SELL,
            rule=lambda frame: frame["close"]
            < frame["low"].rolling(breakout_period).min().shift(1),
            description="Close falls below the prior rolling low.",
        ),
    )
