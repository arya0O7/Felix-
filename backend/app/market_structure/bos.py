"""Break of Structure (BOS) Detector.

Detects when price breaches and closes beyond recent structural swing highs or lows,
confirming trend continuation.
"""

from __future__ import annotations

from app.shared.contracts.candle import Candle
from app.shared.contracts.structure import BOSResult, SwingPoint


class BOSDetector:
    """Detects Bullish and Bearish Break of Structure (BOS)."""

    def detect_bos(
        self, candles: list[Candle], swings: list[SwingPoint]
    ) -> BOSResult:
        """Detect if the latest candle broke structure.

        Args:
            candles: List of OHLCV candles (oldest first).
            swings: List of detected SwingPoints.

        Returns:
            BOSResult details.
        """
        if not candles or not swings:
            return BOSResult(detected=False)

        latest_candle = candles[-1]
        ts = latest_candle.timestamp
        highs = [s for s in swings if s.swing_type == "HIGH" and s.timestamp < ts]
        lows = [s for s in swings if s.swing_type == "LOW" and s.timestamp < ts]

        # Check Bullish BOS: candle closes above the most recent Swing High
        if highs:
            last_high = highs[-1]
            if latest_candle.close > last_high.price:
                return BOSResult(
                    detected=True,
                    direction="Bullish",
                    price=latest_candle.close,
                    timestamp=latest_candle.timestamp,
                    broken_swing_id=last_high.id,
                )

        # Check Bearish BOS: candle closes below the most recent Swing Low
        if lows:
            last_low = lows[-1]
            if latest_candle.close < last_low.price:
                return BOSResult(
                    detected=True,
                    direction="Bearish",
                    price=latest_candle.close,
                    timestamp=latest_candle.timestamp,
                    broken_swing_id=last_low.id,
                )

        return BOSResult(detected=False)
