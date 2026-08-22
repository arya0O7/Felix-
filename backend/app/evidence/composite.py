"""Composite Evidence Snapshot Calculator.

Calculates composite directional scores (bullish_score, bearish_score, neutral_score)
from active weighted evidence objects.
"""

from __future__ import annotations

from collections.abc import Sequence
from datetime import datetime

from app.shared.contracts.evidence import (
    CompositeEvidenceSnapshot,
    EvidenceItem,
)


class CompositeEvidenceCalculator:
    """Calculates composite directional scores from weighted evidence items."""

    def calculate_snapshot(
        self,
        symbol: str,
        timeframe: str,
        active_evidence: Sequence[EvidenceItem],
    ) -> CompositeEvidenceSnapshot:
        """Calculate composite snapshot with bullish, bearish, and neutral scores."""
        if not active_evidence:
            return CompositeEvidenceSnapshot(
                symbol=symbol,
                timeframe=timeframe,
                bullish_score=0,
                bearish_score=0,
                neutral_score=0,
                active_evidence=0,
                top_evidence=[],
            )

        bullish_weighted_sum = 0.0
        bullish_total_weight = 0.0

        bearish_weighted_sum = 0.0
        bearish_total_weight = 0.0

        neutral_weighted_sum = 0.0
        neutral_total_weight = 0.0

        for item in active_evidence:
            if not item.active:
                continue

            item_score = (item.strength * 0.6) + (item.confidence * 0.4)

            if item.direction == "Bullish":
                bullish_weighted_sum += item_score * item.weight
                bullish_total_weight += item.weight
            elif item.direction == "Bearish":
                bearish_weighted_sum += item_score * item.weight
                bearish_total_weight += item.weight
            else:  # Neutral
                neutral_weighted_sum += item_score * item.weight
                neutral_total_weight += item.weight

        bullish_score = (
            int(min(100, max(0, bullish_weighted_sum / bullish_total_weight)))
            if bullish_total_weight > 0
            else 0
        )
        bearish_score = (
            int(min(100, max(0, bearish_weighted_sum / bearish_total_weight)))
            if bearish_total_weight > 0
            else 0
        )
        neutral_score = (
            int(min(100, max(0, neutral_weighted_sum / neutral_total_weight)))
            if neutral_total_weight > 0
            else 0
        )

        # Sort top evidence by weight * strength
        top_items = sorted(
            active_evidence, key=lambda x: x.weight * x.strength, reverse=True
        )[:5]

        latest_ts = max((i.timestamp for i in active_evidence), default=None)

        fallback_ts = datetime.utcnow()
        return CompositeEvidenceSnapshot(
            symbol=symbol,
            timeframe=timeframe,
            bullish_score=bullish_score,
            bearish_score=bearish_score,
            neutral_score=neutral_score,
            active_evidence=len(active_evidence),
            top_evidence=top_items,
            timestamp=latest_ts or fallback_ts,
        )
