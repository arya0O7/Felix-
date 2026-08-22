"""Order Block Detector — Bullish & Bearish OB Detection and Mitigation Tracking.

Identifies institutional Order Blocks (OBs) and tracks their lifecycle:
  - Freshness (Fresh, Tested, Mitigated, Invalidated)
  - Touch count & strength score
"""

from __future__ import annotations

from collections.abc import Sequence

from app.shared.contracts.candle import Candle
from app.shared.contracts.smart_money import OrderBlock


class OrderBlockDetector:
    """Detects Order Blocks and tracks mitigation lifecycle."""

    def detect_order_blocks(self, candles: Sequence[Candle]) -> list[OrderBlock]:
        """Detect Order Blocks and track mitigation against recent candles."""
        if len(candles) < 3:
            return []

        order_blocks: list[OrderBlock] = []

        for i in range(1, len(candles) - 1):
            curr = candles[i]
            nxt = candles[i + 1]

            # Bullish OB: Bearish candle followed by strong bullish displacement
            if (
                curr.close < curr.open
                and nxt.close > nxt.open
                and (nxt.close - nxt.open) > (curr.open - curr.close) * 1.2
            ):
                ob_id = (
                    f"ob:bullish:{curr.symbol}:{curr.timeframe}:"
                    f"{curr.timestamp.isoformat()}"
                )
                ob = OrderBlock(
                    id=ob_id,
                    symbol=curr.symbol,
                    timeframe=curr.timeframe,
                    type="Bullish",
                    price_top=curr.high,
                    price_bottom=curr.low,
                    creation_timestamp=curr.timestamp,
                    freshness="Fresh",
                    touch_count=0,
                    score=88,
                )
                order_blocks.append(ob)

            # Bearish OB: Bullish candle followed by strong bearish displacement
            elif (
                curr.close > curr.open
                and nxt.close < nxt.open
                and (nxt.open - nxt.close) > (curr.close - curr.open) * 1.2
            ):
                ob_id = (
                    f"ob:bearish:{curr.symbol}:{curr.timeframe}:"
                    f"{curr.timestamp.isoformat()}"
                )
                ob = OrderBlock(
                    id=ob_id,
                    symbol=curr.symbol,
                    timeframe=curr.timeframe,
                    type="Bearish",
                    price_top=curr.high,
                    price_bottom=curr.low,
                    creation_timestamp=curr.timestamp,
                    freshness="Fresh",
                    touch_count=0,
                    score=88,
                )
                order_blocks.append(ob)

        # Update mitigation status against candles after OB creation
        updated_obs: list[OrderBlock] = []
        for ob in order_blocks:
            subsequent = [
                c for c in candles if c.timestamp > ob.creation_timestamp
            ]
            freshness = ob.freshness
            touches = 0

            for c in subsequent:
                if ob.type == "Bullish":
                    if c.low <= ob.price_top and c.high >= ob.price_bottom:
                        touches += 1
                        freshness = "Tested"
                    if c.close < ob.price_bottom:
                        freshness = "Invalidated"
                        break
                    elif c.low <= ob.price_bottom:
                        freshness = "Mitigated"
                else:  # Bearish
                    if c.high >= ob.price_bottom and c.low <= ob.price_top:
                        touches += 1
                        freshness = "Tested"
                    if c.close > ob.price_top:
                        freshness = "Invalidated"
                        break
                    elif c.high >= ob.price_top:
                        freshness = "Mitigated"

            updated_obs.append(
                OrderBlock(
                    id=ob.id,
                    symbol=ob.symbol,
                    timeframe=ob.timeframe,
                    type=ob.type,
                    price_top=ob.price_top,
                    price_bottom=ob.price_bottom,
                    creation_timestamp=ob.creation_timestamp,
                    freshness=freshness,  # type: ignore[arg-type]
                    touch_count=touches,
                    score=max(0, ob.score - (touches * 10)),
                )
            )

        return [ob for ob in updated_obs if ob.freshness != "Invalidated"]
