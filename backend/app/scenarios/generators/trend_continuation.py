"""Trend Continuation Scenario Generator.

Generates TrendContinuation scenarios when market structure trend and evidence align.
"""

from __future__ import annotations

from datetime import datetime, timezone
import uuid

from app.scenarios.generators.base import BaseScenarioGenerator
from app.shared.contracts.evidence import CompositeEvidenceSnapshot, EvidenceItem
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus, ScenarioType


from app.core import clock


class TrendContinuationGenerator(BaseScenarioGenerator):
    """Generates Trend Continuation scenarios."""

    @property
    def generator_name(self) -> str:
        return "TrendContinuationGenerator"

    def generate_scenarios(
        self,
        symbol: str,
        timeframe: str,
        evidence_items: list[EvidenceItem],
        composite: CompositeEvidenceSnapshot | None = None,
    ) -> list[ScenarioItem]:
        scenarios: list[ScenarioItem] = []
        now = clock.now()

        bullish_trend = [
            e
            for e in evidence_items
            if "Bullish Trend" in e.name or e.direction == "Bullish"
        ]
        bearish_trend = [
            e
            for e in evidence_items
            if "Bearish Trend" in e.name or e.direction == "Bearish"
        ]

        if len(bullish_trend) >= 2 or (composite and composite.bullish_score >= 60):
            score_val = composite.bullish_score if composite else 65
            prob = round(min(0.85, score_val / 100.0), 2)
            scenarios.append(
                ScenarioItem(
                    id=str(uuid.uuid4()),
                    symbol=symbol,
                    timeframe=timeframe,
                    title=f"Bullish Trend Continuation on {timeframe}",
                    type=ScenarioType.TREND_CONTINUATION,
                    status=ScenarioStatus.ACTIVE,
                    probability=prob,
                    confidence=88,
                    expected_move_percent=1.5,
                    expected_duration="2-6 hours",
                    trigger_conditions=[
                        "Price respects higher low structure",
                        "Hold above key discount demand zone",
                    ],
                    invalidation_conditions=[
                        "Close below recent higher low swing point",
                        "Bearish CHoCH confirmed on higher timeframe",
                    ],
                    supporting_evidence=[e.name for e in bullish_trend[:4]],
                    risk_level="Medium",
                    timestamp=now,
                )
            )

        if len(bearish_trend) >= 2 or (composite and composite.bearish_score >= 60):
            score_val = composite.bearish_score if composite else 65
            prob = round(min(0.85, score_val / 100.0), 2)
            scenarios.append(
                ScenarioItem(
                    id=str(uuid.uuid4()),
                    symbol=symbol,
                    timeframe=timeframe,
                    title=f"Bearish Trend Continuation on {timeframe}",
                    type=ScenarioType.TREND_CONTINUATION,
                    status=ScenarioStatus.ACTIVE,
                    probability=prob,
                    confidence=85,
                    expected_move_percent=1.5,
                    expected_duration="2-6 hours",
                    trigger_conditions=[
                        "Price respects lower high structure",
                        "Reject premium supply zone",
                    ],
                    invalidation_conditions=[
                        "Close above recent lower high swing point",
                        "Bullish CHoCH confirmed",
                    ],
                    supporting_evidence=[e.name for e in bearish_trend[:4]],
                    risk_level="Medium",
                    timestamp=now,
                )
            )

        return scenarios
