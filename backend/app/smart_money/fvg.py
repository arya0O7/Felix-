"""Fair Value Gap (FVG) Detector — Bullish & Bearish Imbalance Gaps.

Detects FVGs across 3-candle patterns and tracks fill state
(Open, Partially Filled, Fully Filled).
"""

from __future__ import annotations

from collections.abc import Sequence

from app.shared.contracts.candle import Candle
from app.shared.contracts.smart_money import FairValueGap


class FairValueGapDetector:
    """Detects Fair Value Gaps (FVG) and tracks fill percentage."""

    def detect_fvgs(self, candles: Sequence[Candle]) -> list[FairValueGap]:
        """Detect FVGs and evaluate fill progression."""
        if len(candles) < 3:
            return []

        fvgs: list[FairValueGap] = []

        for i in range(len(candles) - 2):
            c1 = candles[i]
            c2 = candles[i + 1]
            c3 = candles[i + 2]

            # Bullish FVG: Low of candle 3 is greater than High of candle 1
            if c3.low > c1.high:
                fvg_id = (
                    f"fvg:bullish:{c2.symbol}:{c2.timeframe}:"
                    f"{c2.timestamp.isoformat()}"
                )
                gap_size = c3.low - c1.high
                fvgs.append(
                    FairValueGap(
                        id=fvg_id,
                        symbol=c2.symbol,
                        timeframe=c2.timeframe,
                        type="Bullish",
                        top_price=c3.low,
                        bottom_price=c1.high,
                        gap_size=gap_size,
                        creation_timestamp=c2.timestamp,
                        status="Open",
                        fill_percentage=0.0,
                    )
                )

            # Bearish FVG: High of candle 3 is less than Low of candle 1
            elif c3.high < c1.low:
                fvg_id = (
                    f"fvg:bearish:{c2.symbol}:{c2.timeframe}:"
                    f"{c2.timestamp.isoformat()}"
                )
                gap_size = c1.low - c3.high
                fvgs.append(
                    FairValueGap(
                        id=fvg_id,
                        symbol=c2.symbol,
                        timeframe=c2.timeframe,
                        type="Bearish",
                        top_price=c1.low,
                        bottom_price=c3.high,
                        gap_size=gap_size,
                        creation_timestamp=c2.timestamp,
                        status="Open",
                        fill_percentage=0.0,
                    )
                )

        # Track fill progress with subsequent candles
        updated_fvgs: list[FairValueGap] = []
        for fvg in fvgs:
            subsequent = [
                c for c in candles if c.timestamp > fvg.creation_timestamp
            ]
            fill_pct = 0.0
            status = fvg.status

            for c in subsequent:
                if fvg.type == "Bullish":
                    if c.low < fvg.top_price:
                        depth = min(fvg.top_price - c.low, fvg.gap_size)
                        fill_pct = max(fill_pct, (depth / fvg.gap_size) * 100.0)
                else:  # Bearish
                    if c.high > fvg.bottom_price:
                        depth = min(c.high - fvg.bottom_price, fvg.gap_size)
                        fill_pct = max(fill_pct, (depth / fvg.gap_size) * 100.0)

            if fill_pct >= 99.0:
                status = "Fully Filled"
                fill_pct = 100.0
            elif fill_pct > 0.0:
                status = "Partially Filled"
            else:
                status = "Open"

            updated_fvgs.append(
                FairValueGap(
                    id=fvg.id,
                    symbol=fvg.symbol,
                    timeframe=fvg.timeframe,
                    type=fvg.type,
                    top_price=fvg.top_price,
                    bottom_price=fvg.bottom_price,
                    gap_size=fvg.gap_size,
                    creation_timestamp=fvg.creation_timestamp,
                    status=status,  # type: ignore[arg-type]
                    fill_percentage=round(fill_pct, 2),
                )
            )

        return updated_fvgs
