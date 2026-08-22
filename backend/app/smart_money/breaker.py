"""Breaker Block Detector — Failed OB Transition to Support/Resistance.

Identifies Breaker Blocks when an Order Block is breached and flips
structural support/resistance.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.shared.contracts.candle import Candle
from app.shared.contracts.smart_money import BreakerBlock, OrderBlock


class BreakerBlockDetector:
    """Detects Breaker Blocks from breached Order Blocks."""

    def detect_breakers(
        self, candles: Sequence[Candle], order_blocks: list[OrderBlock]
    ) -> list[BreakerBlock]:
        """Detect breaker blocks when OBs fail and invert support/resistance."""
        if not candles or not order_blocks:
            return []

        breakers: list[BreakerBlock] = []
        latest = candles[-1]

        for ob in order_blocks:
            # Bullish Breaker: Failed Bearish OB breached to the upside
            if ob.type == "Bearish" and latest.close > ob.price_top:
                b_id = (
                    f"breaker:bullish:{ob.symbol}:{ob.timeframe}:"
                    f"{ob.creation_timestamp.isoformat()}"
                )
                breakers.append(
                    BreakerBlock(
                        id=b_id,
                        symbol=ob.symbol,
                        timeframe=ob.timeframe,
                        type="Bullish",
                        top_price=ob.price_top,
                        bottom_price=ob.price_bottom,
                        timestamp=latest.timestamp,
                        mitigated=False,
                    )
                )
            # Bearish Breaker: Failed Bullish OB breached to the downside
            elif ob.type == "Bullish" and latest.close < ob.price_bottom:
                b_id = (
                    f"breaker:bearish:{ob.symbol}:{ob.timeframe}:"
                    f"{ob.creation_timestamp.isoformat()}"
                )
                breakers.append(
                    BreakerBlock(
                        id=b_id,
                        symbol=ob.symbol,
                        timeframe=ob.timeframe,
                        type="Bearish",
                        top_price=ob.price_top,
                        bottom_price=ob.price_bottom,
                        timestamp=latest.timestamp,
                        mitigated=False,
                    )
                )

        return breakers
