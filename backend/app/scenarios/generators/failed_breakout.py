"""Failed Breakout (Fakeout / SFP) Scenario Generator.

Generates FailedBreakout scenarios when breakout fails to sustain volume and reverses.
"""

from __future__ import annotations

from datetime import datetime, timezone
import uuid

from app.core import clock
from app.scenarios.generators.base import BaseScenarioGenerator
from app.shared.contracts.evidence import CompositeEvidenceSnapshot, EvidenceItem
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus, ScenarioType


class FailedBreakoutGenerator(BaseScenarioGenerator):
    """Generates Failed Breakout (Fakeout) scenarios."""

    @property
    def generator_name(self) -> str:
        return "FailedBreakoutGenerator"

    def generate_scenarios(
        self,
        symbol: str,
        timeframe: str,
        evidence_items: list[EvidenceItem],
        composite: CompositeEvidenceSnapshot | None = None,
    ) -> list[ScenarioItem]:
        scenarios: list[ScenarioItem] = []
        now = clock.now()

        sweep_or_ob = [
            e
            for e in evidence_items
            if "Sweep" in e.name or "Order Block" in e.name
        ]

        if len(sweep_or_ob) >= 2:
            scenarios.append(
                ScenarioItem(
                    id=str(uuid.uuid4()),
                    symbol=symbol,
                    timeframe=timeframe,
                    title="Failed Breakout (Fakeout Reversal)",
                    type=ScenarioType.FAILED_BREAKOUT,
                    status=ScenarioStatus.ACTIVE,
                    probability=0.58,
                    confidence=80,
                    expected_move_percent=2.0,
                    expected_duration="1-4 hours",
                    trigger_conditions=[
                        "Attempted breakout level fails to hold",
                        "Aggressive opposite directional volume surge",
                    ],
                    invalidation_conditions=[
                        "Re-breakout and close beyond fakeout extreme high/low",
                    ],
                    supporting_evidence=[e.name for e in sweep_or_ob[:3]],
                    risk_level="High",
                    timestamp=now,
                )
            )

        return scenarios
