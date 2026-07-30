"""Reversal Scenario Generator.

Generates Reversal scenarios when CHoCH or structural shift evidence emerges.
"""

from __future__ import annotations

from datetime import datetime, timezone
import uuid

from app.scenarios.generators.base import BaseScenarioGenerator
from app.shared.contracts.evidence import CompositeEvidenceSnapshot, EvidenceItem
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus, ScenarioType


from app.core import clock


class ReversalGenerator(BaseScenarioGenerator):
    """Generates Reversal scenarios."""

    @property
    def generator_name(self) -> str:
        return "ReversalGenerator"

    def generate_scenarios(
        self,
        symbol: str,
        timeframe: str,
        evidence_items: list[EvidenceItem],
        composite: CompositeEvidenceSnapshot | None = None,
    ) -> list[ScenarioItem]:
        scenarios: list[ScenarioItem] = []
        now = clock.now()

        choch_items = [
            e
            for e in evidence_items
            if "CHoCH" in e.name or "Change of Character" in e.name
        ]
        sd_items = [
            e for e in evidence_items if "Supply" in e.name or "Demand" in e.name
        ]

        for choch in choch_items:
            direction = choch.direction
            prob = round(min(0.70, (choch.strength * choch.confidence) / 10000.0), 2)
            scenarios.append(
                ScenarioItem(
                    id=str(uuid.uuid4()),
                    symbol=symbol,
                    timeframe=timeframe,
                    title=f"Structural {direction} Reversal (CHoCH)",
                    type=ScenarioType.REVERSAL,
                    status=ScenarioStatus.ACTIVE,
                    probability=prob,
                    confidence=choch.confidence,
                    expected_move_percent=2.5,
                    expected_duration="4-12 hours",
                    trigger_conditions=[
                        "Confirmed CHoCH breaking prior swing structure",
                        "Mitigation of extreme supply/demand zone",
                    ],
                    invalidation_conditions=[
                        "New high/low established violating CHoCH swing point",
                        "Failed mitigation with immediate trend re-expansion",
                    ],
                    supporting_evidence=[choch.name] + [sd.name for sd in sd_items[:2]],
                    risk_level="High",
                    timestamp=now,
                )
            )

        return scenarios
