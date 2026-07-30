"""Market Structure Analyzer — HH, HL, LH, LL Classification.

Evaluates sequences of Swing Highs and Swing Lows to identify structural progression
(Higher Highs, Higher Lows, Lower Highs, Lower Lows).
"""

from __future__ import annotations

from app.shared.contracts.structure import MajorStructureFlags, SwingPoint


class StructureAnalyzer:
    """Classifies structural points (HH, HL, LH, LL) from swing history."""

    def analyze_structure(self, swings: list[SwingPoint]) -> MajorStructureFlags:
        """Analyze swing sequence to determine structural flags.

        Args:
            swings: List of SwingPoint objects ordered chronologically.

        Returns:
            MajorStructureFlags containing hh, hl, lh, ll status.
        """
        highs = [s for s in swings if s.swing_type == "HIGH"]
        lows = [s for s in swings if s.swing_type == "LOW"]

        hh = False
        lh = False
        hl = False
        ll = False

        if len(highs) >= 2:
            latest_high = highs[-1]
            prev_high = highs[-2]
            if latest_high.price > prev_high.price:
                hh = True
            else:
                lh = True

        if len(lows) >= 2:
            latest_low = lows[-1]
            prev_low = lows[-2]
            if latest_low.price > prev_low.price:
                hl = True
            else:
                ll = True

        return MajorStructureFlags(hh=hh, hl=hl, lh=lh, ll=ll)

    def get_latest_swings(
        self, swings: list[SwingPoint]
    ) -> tuple[SwingPoint | None, SwingPoint | None]:
        """Extract the most recent Swing High and Swing Low."""
        highs = [s for s in swings if s.swing_type == "HIGH"]
        lows = [s for s in swings if s.swing_type == "LOW"]

        latest_high = highs[-1] if highs else None
        latest_low = lows[-1] if lows else None

        return latest_high, latest_low
