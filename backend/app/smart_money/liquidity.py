"""Liquidity Analyzer — EQH, EQL, BSL, SSL, Liquidity Sweeps, Stop Hunts.


Identifies liquidity pools and detects institutional liquidity sweeps and stop hunts.
"""

from __future__ import annotations

from typing import Sequence

from app.shared.contracts.candle import Candle
from app.shared.contracts.liquidity import LiquidityLevel, LiquiditySweep
from app.shared.contracts.structure import SwingPoint


class LiquidityAnalyzer:
    """Analyzes liquidity levels and detects liquidity sweeps/stop hunts."""

    def __init__(self, tolerance_pct: float = 0.0005) -> None:
        self.tolerance_pct = tolerance_pct

    def detect_liquidity_levels(
        self, candles: Sequence[Candle], swings: list[SwingPoint]
    ) -> tuple[list[LiquidityLevel], list[LiquidityLevel]]:
        """Identify BSL and SSL levels including EQH & EQL."""
        if not swings:
            return [], []

        bsl_levels: list[LiquidityLevel] = []
        ssl_levels: list[LiquidityLevel] = []

        high_swings = [s for s in swings if s.swing_type == "HIGH"]
        low_swings = [s for s in swings if s.swing_type == "LOW"]

        # 1. Detect Equal Highs (EQH) or standard BSL
        for i, s1 in enumerate(high_swings):
            is_eqh = False
            touch_count = 1
            for s2 in high_swings[i + 1 :]:
                if abs(s1.price - s2.price) / s1.price <= self.tolerance_pct:
                    is_eqh = True
                    touch_count += 1

            lvl_type = "EQH" if is_eqh else "BSL"
            bsl_id = (
                f"{s1.symbol}:{s1.timeframe}:{lvl_type}:{s1.timestamp.isoformat()}"
            )
            bsl_levels.append(
                LiquidityLevel(
                    id=bsl_id,
                    symbol=s1.symbol,
                    timeframe=s1.timeframe,
                    type=lvl_type,  # type: ignore[arg-type]
                    price=s1.price,
                    touch_count=touch_count,
                    timestamp=s1.timestamp,
                    active=True,
                )
            )

        # 2. Detect Equal Lows (EQL) or standard SSL
        for i, s1 in enumerate(low_swings):
            is_eql = False
            touch_count = 1
            for s2 in low_swings[i + 1 :]:
                if abs(s1.price - s2.price) / s1.price <= self.tolerance_pct:
                    is_eql = True
                    touch_count += 1

            lvl_type = "EQL" if is_eql else "SSL"
            ssl_id = (
                f"{s1.symbol}:{s1.timeframe}:{lvl_type}:{s1.timestamp.isoformat()}"
            )
            ssl_levels.append(
                LiquidityLevel(
                    id=ssl_id,
                    symbol=s1.symbol,
                    timeframe=s1.timeframe,
                    type=lvl_type,  # type: ignore[arg-type]
                    price=s1.price,
                    touch_count=touch_count,
                    timestamp=s1.timestamp,
                    active=True,
                )
            )

        return bsl_levels, ssl_levels

    def detect_latest_sweep(
        self,
        candles: Sequence[Candle],
        bsl_levels: list[LiquidityLevel],
        ssl_levels: list[LiquidityLevel],
    ) -> LiquiditySweep | None:
        """Detect if the latest candle performed a liquidity sweep."""
        if not candles:
            return None

        latest = candles[-1]

        for bsl in bsl_levels:
            if bsl.timestamp < latest.timestamp:
                if latest.high > bsl.price >= latest.close:
                    sweep_id = (
                        f"sweep:bsl:{latest.symbol}:{latest.timeframe}:"
                        f"{latest.timestamp.isoformat()}"
                    )
                    return LiquiditySweep(
                        id=sweep_id,
                        symbol=latest.symbol,
                        timeframe=latest.timeframe,
                        direction="Buy-side Sweep",
                        price=latest.high,
                        swept_level_id=bsl.id,
                        timestamp=latest.timestamp,
                        confidence=92,
                        status="Confirmed",
                    )

        for ssl in ssl_levels:
            if ssl.timestamp < latest.timestamp:
                if latest.low < ssl.price <= latest.close:
                    sweep_id = (
                        f"sweep:ssl:{latest.symbol}:{latest.timeframe}:"
                        f"{latest.timestamp.isoformat()}"
                    )
                    return LiquiditySweep(
                        id=sweep_id,
                        symbol=latest.symbol,
                        timeframe=latest.timeframe,
                        direction="Sell-side Sweep",
                        price=latest.low,
                        swept_level_id=ssl.id,
                        timestamp=latest.timestamp,
                        confidence=92,
                        status="Confirmed",
                    )

        return None
