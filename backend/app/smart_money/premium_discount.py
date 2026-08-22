"""Premium / Discount Analyzer — Dealing Range & Equilibrium.

Calculates Equilibrium (50% level) and classifies price as Premium (>50%)
or Discount (<50%) with exact percentage depth.
"""

from __future__ import annotations

from collections.abc import Sequence

from app.shared.contracts.candle import Candle
from app.shared.contracts.smart_money import PremiumDiscountZone


class PremiumDiscountAnalyzer:
    """Calculates Premium / Discount zones for dealing range."""

    def analyze(self, candles: Sequence[Candle]) -> PremiumDiscountZone:
        """Analyze current price relative to dealing range."""
        if not candles:
            raise ValueError("Candle sequence cannot be empty")

        symbol = candles[0].symbol
        timeframe = candles[0].timeframe

        range_high = max(c.high for c in candles)
        range_low = min(c.low for c in candles)

        if range_high == range_low:
            equilibrium = range_high
            pct = 50.0
            zone = "Equilibrium"
        else:
            equilibrium = range_low + (range_high - range_low) * 0.5
            current_price = candles[-1].close
            pct = ((current_price - range_low) / (range_high - range_low)) * 100.0
            pct = max(0.0, min(100.0, pct))

            if pct > 55.0:
                zone = "Premium"
            elif pct < 45.0:
                zone = "Discount"
            else:
                zone = "Equilibrium"

        return PremiumDiscountZone(
            symbol=symbol,
            timeframe=timeframe,
            range_high=range_high,
            range_low=range_low,
            equilibrium=equilibrium,
            zone=zone,  # type: ignore[arg-type]
            percentage=round(pct, 2),
        )
