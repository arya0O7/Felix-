"""Imbalance Analyzer — Volume & Price Imbalances.

Identifies single-sided price/volume imbalances and delivery efficiency state.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.shared.contracts.candle import Candle
from app.shared.contracts.smart_money import Imbalance


class ImbalanceAnalyzer:
    """Analyzes price and volume imbalances."""

    def analyze_imbalances(self, candles: Sequence[Candle]) -> list[Imbalance]:
        """Detect volume and price imbalances in recent candles."""
        if len(candles) < 2:
            return []

        imbalances: list[Imbalance] = []

        for i in range(1, len(candles)):
            prev = candles[i - 1]
            curr = candles[i]

            # Price gap imbalance (no overlap between candle low/high)
            if curr.low > prev.high:
                imb_id = (
                    f"imb:price:{curr.symbol}:{curr.timeframe}:"
                    f"{curr.timestamp.isoformat()}"
                )
                imbalances.append(
                    Imbalance(
                        id=imb_id,
                        symbol=curr.symbol,
                        timeframe=curr.timeframe,
                        type="Price Imbalance",
                        price_level=curr.low,
                        timestamp=curr.timestamp,
                        delivery_state="Inefficient",
                    )
                )
            elif curr.high < prev.low:
                imb_id = (
                    f"imb:price:{curr.symbol}:{curr.timeframe}:"
                    f"{curr.timestamp.isoformat()}"
                )
                imbalances.append(
                    Imbalance(
                        id=imb_id,
                        symbol=curr.symbol,
                        timeframe=curr.timeframe,
                        type="Price Imbalance",
                        price_level=curr.high,
                        timestamp=curr.timestamp,
                        delivery_state="Inefficient",
                    )
                )

            # Volume spike imbalance (>2.5x volume of prev)
            if prev.volume > 0 and curr.volume > prev.volume * 2.5:
                imb_id = (
                    f"imb:vol:{curr.symbol}:{curr.timeframe}:"
                    f"{curr.timestamp.isoformat()}"
                )
                imbalances.append(
                    Imbalance(
                        id=imb_id,
                        symbol=curr.symbol,
                        timeframe=curr.timeframe,
                        type="Volume Imbalance",
                        price_level=curr.close,
                        timestamp=curr.timestamp,
                        delivery_state="Inefficient",
                    )
                )

        return imbalances
