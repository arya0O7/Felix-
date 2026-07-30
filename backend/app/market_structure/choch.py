"""Change of Character (CHoCH) Detector.

Detects structural trend reversals when price breaches the key swing point that formed
the previous trend's extreme.
"""

from __future__ import annotations

from app.shared.contracts.candle import Candle
from app.shared.contracts.structure import CHoCHResult, SwingPoint


class CHoCHDetector:
    """Detects Change of Character (CHoCH) structural reversals."""

    def detect_choch(
        self,
        candles: list[Candle],
        swings: list[SwingPoint],
        current_trend: str,
    ) -> CHoCHResult:
        """Detect CHoCH structural reversal.

        Args:
            candles: List of OHLCV candles (oldest first).
            swings: List of SwingPoints.
            current_trend: Current classified trend (e.g., "Bullish", "Bearish").

        Returns:
            CHoCHResult.
        """
        if not candles or len(swings) < 2:
            return CHoCHResult(detected=False)

        latest_candle = candles[-1]
        ts = latest_candle.timestamp
        highs = [s for s in swings if s.swing_type == "HIGH" and s.timestamp < ts]
        lows = [s for s in swings if s.swing_type == "LOW" and s.timestamp < ts]

        # Bullish -> Bearish CHoCH: Price breaks below key Higher Low
        if "Bullish" in current_trend and lows:
            key_low = lows[-1]
            if latest_candle.close < key_low.price:
                return CHoCHResult(
                    detected=True,
                    direction="Bearish",
                    previous_trend=current_trend,
                    new_trend="Bearish",
                    confirmation_timestamp=latest_candle.timestamp,
                    broken_swing_id=key_low.id,
                )

        # Bearish -> Bullish CHoCH: Price breaks above key Lower High
        if "Bearish" in current_trend and highs:
            key_high = highs[-1]
            if latest_candle.close > key_high.price:
                return CHoCHResult(
                    detected=True,
                    direction="Bullish",
                    previous_trend=current_trend,
                    new_trend="Bullish",
                    confirmation_timestamp=latest_candle.timestamp,
                    broken_swing_id=key_high.id,
                )

        return CHoCHResult(detected=False)
