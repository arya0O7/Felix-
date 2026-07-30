"""Trend Classifier — 7-State Price-Structure Trend Analysis.

Classifies trend based purely on price structure (swings and breaks),
without any moving averages or technical indicators.
"""

from __future__ import annotations

from typing import Literal

from app.shared.contracts.structure import BOSResult, MajorStructureFlags, SwingPoint

TrendType = Literal[
    "Strong Bullish",
    "Bullish",
    "Weak Bullish",
    "Neutral",
    "Weak Bearish",
    "Bearish",
    "Strong Bearish",
]


class TrendClassifier:
    """Classifies structural trend on a 7-stage scale."""

    def classify_trend(
        self,
        flags: MajorStructureFlags,
        swings: list[SwingPoint],
        bos: BOSResult,
    ) -> TrendType:
        """Determine trend classification from structure flags, swings, and BOS.

        Args:
            flags: MajorStructureFlags (hh, hl, lh, ll).
            swings: List of SwingPoints.
            bos: Latest BOSResult.

        Returns:
            One of the 7 trend states.
        """
        # Strong Bullish: HH + HL and active Bullish BOS
        if flags.hh and flags.hl and bos.detected and bos.direction == "Bullish":
            return "Strong Bullish"

        # Bullish: Both HH and HL present
        if flags.hh and flags.hl:
            return "Bullish"

        # Weak Bullish: HH present but no HL (or LH present alongside HH)
        if flags.hh and not flags.ll:
            return "Weak Bullish"

        # Strong Bearish: LH + LL and active Bearish BOS
        if flags.lh and flags.ll and bos.detected and bos.direction == "Bearish":
            return "Strong Bearish"

        # Bearish: Both LH and LL present
        if flags.lh and flags.ll:
            return "Bearish"

        # Weak Bearish: LL present but no LH (or HL present alongside LL)
        if flags.ll and not flags.hh:
            return "Weak Bearish"

        return "Neutral"
