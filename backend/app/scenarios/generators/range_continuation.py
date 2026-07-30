"""Range Continuation Scenario Generator.

Generates RangeContinuation scenarios when market context indicates low volatility
or equilibrium dealing.
"""

from __future__ import annotations

from datetime import datetime, timezone
import uuid

from app.scenarios.generators.base import BaseScenarioGenerator
from app.shared.contracts.evidence import CompositeEvidenceSnapshot, EvidenceItem
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus, ScenarioType


from app.core import clock


class RangeContinuationGenerator(BaseScenarioGenerator):
    """Generates Range Continuation scenarios."""

    @property
    def generator_name(self) -> str:
        return "RangeContinuationGenerator"

    def generate_scenarios(
        self,
        symbol: str,
        timeframe: str,
        evidence_items: list[EvidenceItem],
        composite: CompositeEvidenceSnapshot | None = None,
    ) -> list[ScenarioItem]:
        scenarios: list[ScenarioItem] = []
        now = clock.now()

        is_neutral = (
            composite and composite.neutral_score >= 40
        ) or any("Neutral" in e.direction for e in evidence_items)

        if is_neutral:
            score_val = composite.neutral_score if composite else 50
            prob = round(min(0.70, score_val / 100.0), 2)
            supporting = [
                e.name for e in evidence_items if e.direction == "Neutral"
            ][:3]

            scenarios.append(
                ScenarioItem(
                    id=str(uuid.uuid4()),
                    symbol=symbol,
                    timeframe=timeframe,
                    title=f"Range Bound Consolidation on {timeframe}",
                    type=ScenarioType.RANGE_CONTINUATION,
                    status=ScenarioStatus.ACTIVE,
                    probability=prob,
                    confidence=75,
                    expected_move_percent=0.8,
                    expected_duration="4-12 hours",
                    trigger_conditions=[
                        "Price remains bounded between range high and low",
                        "Equilibrium (50% level) acts as magnet",
                    ],
                    invalidation_conditions=[
                        "Candle close outside range boundaries with expansion",
                    ],
                    supporting_evidence=supporting,
                    risk_level="Low",
                    timestamp=now,
                )
            )

        return scenarios
