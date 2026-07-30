"""Structure Confidence Score Calculator.

Computes a deterministic 0–100 score quantifying the structural clarity,
swing consistency, and break quality of the analyzed market state.
"""

from __future__ import annotations

from app.shared.contracts.structure import (
    BOSResult,
    CHoCHResult,
    MajorStructureFlags,
    SwingPoint,
)


class ConfidenceCalculator:
    """Calculates deterministic structure confidence (0–100)."""

    def calculate_confidence(
        self,
        flags: MajorStructureFlags,
        swings: list[SwingPoint],
        bos: BOSResult,
        choch: CHoCHResult,
        trend: str,
    ) -> int:
        """Compute structure confidence score.

        Args:
            flags: Structure flags (hh, hl, lh, ll).
            swings: List of detected swings.
            bos: Latest BOS result.
            choch: Latest CHoCH result.
            trend: Current classified trend.

        Returns:
            Integer score from 0 to 100.
        """
        score = 50  # Base neutral score

        # 1. Swing Consistency (up to +30)
        num_swings = len(swings)
        if num_swings >= 6:
            score += 30
        elif num_swings >= 4:
            score += 20
        elif num_swings >= 2:
            score += 10
        else:
            score -= 20

        # 2. Structural Alignment (up to +30)
        if trend in ("Strong Bullish", "Strong Bearish"):
            score += 25
        elif trend in ("Bullish", "Bearish"):
            score += 15
        elif trend in ("Weak Bullish", "Weak Bearish"):
            score += 5
        else:  # Neutral
            score -= 10

        # 3. Break Quality / Confirmation (up to +20)
        if bos.detected:
            score += 15
        if choch.detected:
            # Reversal in progress temporarily reduces score uncertainty
            score -= 5

        # Clamp between 0 and 100
        return max(0, min(100, score))
