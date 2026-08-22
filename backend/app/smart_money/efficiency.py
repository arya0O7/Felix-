"""Market Efficiency Analyzer — Efficiency Score & Market Regime Classification.

Measures price delivery efficiency (0-100) and classifies market state into:
  - Clean Trend
  - Choppy Market
  - Compression
  - Expansion
  - Volatility Regime
"""

from __future__ import annotations

from collections.abc import Sequence

from app.shared.contracts.candle import Candle
from app.shared.contracts.smart_money import MarketEfficiency


class MarketEfficiencyAnalyzer:
    """Computes Market Efficiency score (0-100) and regime state."""

    def analyze(self, candles: Sequence[Candle]) -> MarketEfficiency:
        """Analyze price efficiency across recent candles."""
        if not candles:
            raise ValueError("Candle sequence cannot be empty")

        symbol = candles[0].symbol
        timeframe = candles[0].timeframe

        if len(candles) < 5:
            return MarketEfficiency(
                symbol=symbol,
                timeframe=timeframe,
                score=50,
                state="Choppy Market",
            )

        # Calculate total price movement vs displacement (Kaufman Efficiency Ratio approach)
        displacement = abs(candles[-1].close - candles[0].open)
        path_length = sum(abs(candles[i].close - candles[i - 1].close) for i in range(1, len(candles)))

        er = (displacement / path_length) if path_length > 0 else 0.0
        score = int(min(100, max(0, er * 100)))

        # Determine regime state
        avg_range = sum(c.high - c.low for c in candles) / len(candles)
        recent_range = candles[-1].high - candles[-1].low

        if score >= 70:
            state = "Clean Trend"
        elif recent_range > avg_range * 2.0:
            state = "Expansion"
        elif recent_range < avg_range * 0.5:
            state = "Compression"
        elif recent_range > avg_range * 1.5:
            state = "Volatility Regime"
        else:
            state = "Choppy Market"

        return MarketEfficiency(
            symbol=symbol,
            timeframe=timeframe,
            score=score,
            state=state,  # type: ignore[arg-type]
        )
