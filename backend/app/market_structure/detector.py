"""Swing High and Swing Low Detector.

Identifies price pivots (Swing Highs and Swing Lows) from sequence of OHLCV candles
using configurable left/right window sensitivity.
"""

from __future__ import annotations

from app.shared.contracts.candle import Candle
from app.shared.contracts.structure import SwingPoint


class SwingDetector:
    """Detects Swing Highs and Swing Lows from candle sequences.

    Usage:
        detector = SwingDetector(left_bars=2, right_bars=2)
        swings = detector.detect_swings(candles)
    """

    def __init__(self, left_bars: int = 2, right_bars: int = 2) -> None:
        if left_bars < 1 or right_bars < 1:
            raise ValueError("left_bars and right_bars must be at least 1")
        self.left_bars = left_bars
        self.right_bars = right_bars

    def detect_swings(
        self, candles: list[Candle], level: str = "MAJOR"
    ) -> list[SwingPoint]:
        """Detect all valid swing points in the provided candle list.

        Args:
            candles: List of OHLCV candles ordered chronologically (oldest first).
            level: Structural level label ("MAJOR" or "MINOR").

        Returns:
            List of detected SwingPoint objects.
        """
        if len(candles) < self.left_bars + self.right_bars + 1:
            return []

        swings: list[SwingPoint] = []
        n = len(candles)

        for i in range(self.left_bars, n - self.right_bars):
            current = candles[i]

            # Check Swing High
            is_high = True
            for k in range(1, self.left_bars + 1):
                if current.high <= candles[i - k].high:
                    is_high = False
                    break
            if is_high:
                for k in range(1, self.right_bars + 1):
                    if current.high < candles[i + k].high:
                        is_high = False
                        break

            if is_high:
                swing_id = (
                    f"{current.symbol}:{current.timeframe}:HIGH:{current.timestamp.isoformat()}"
                )
                swings.append(
                    SwingPoint(
                        id=swing_id,
                        symbol=current.symbol,
                        timeframe=current.timeframe,
                        swing_type="HIGH",
                        level=level,  # type: ignore[arg-type]
                        price=current.high,
                        timestamp=current.timestamp,
                        index=i,
                    )
                )

            # Check Swing Low
            is_low = True
            for k in range(1, self.left_bars + 1):
                if current.low >= candles[i - k].low:
                    is_low = False
                    break
            if is_low:
                for k in range(1, self.right_bars + 1):
                    if current.low > candles[i + k].low:
                        is_low = False
                        break

            if is_low:
                swing_id = (
                    f"{current.symbol}:{current.timeframe}:LOW:{current.timestamp.isoformat()}"
                )
                swings.append(
                    SwingPoint(
                        id=swing_id,
                        symbol=current.symbol,
                        timeframe=current.timeframe,
                        swing_type="LOW",
                        level=level,  # type: ignore[arg-type]
                        price=current.low,
                        timestamp=current.timestamp,
                        index=i,
                    )
                )

        return sorted(swings, key=lambda s: s.timestamp)
