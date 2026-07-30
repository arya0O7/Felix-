"""Liquidity Sweep Scenario Generator.

Generates LiquiditySweep scenarios when sweep / SFP evidence is present.
"""

from __future__ import annotations

from datetime import datetime, timezone
import uuid

from app.scenarios.generators.base import BaseScenarioGenerator
from app.shared.contracts.evidence import CompositeEvidenceSnapshot, EvidenceItem
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus, ScenarioType


from app.core import clock


class LiquiditySweepGenerator(BaseScenarioGenerator):
    """Generates Liquidity Sweep scenarios."""

    @property
    def generator_name(self) -> str:
        return "LiquiditySweepGenerator"

    def generate_scenarios(
        self,
        symbol: str,
        timeframe: str,
        evidence_items: list[EvidenceItem],
        composite: CompositeEvidenceSnapshot | None = None,
    ) -> list[ScenarioItem]:
        scenarios: list[ScenarioItem] = []
        now = clock.now()

        sweep_items = [
            e
            for e in evidence_items
            if "Sweep" in e.name or "Liquidity Sweep" in e.name
        ]

        for sweep in sweep_items:
            direction = sweep.direction
            prob = round(
                min(0.80, (sweep.strength * sweep.confidence) / 10000.0 + 0.05), 2
            )
            scenarios.append(
                ScenarioItem(
                    id=str(uuid.uuid4()),
                    symbol=symbol,
                    timeframe=timeframe,
                    title=f"Liquidity Sweep & Reclaim ({direction})",
                    type=ScenarioType.LIQUIDITY_SWEEP,
                    status=ScenarioStatus.ACTIVE,
                    probability=prob,
                    confidence=sweep.confidence,
                    expected_move_percent=1.8,
                    expected_duration="1-3 hours",
                    trigger_conditions=[
                        "Liquidity sweep confirmed beyond key equal high/low",
                        "Price body closes back inside previous range",
                    ],
                    invalidation_conditions=[
                        "Continued price expansion past liquidity pool without reclaim",
                    ],
                    supporting_evidence=[sweep.name],
                    risk_level="Medium",
                    timestamp=now,
                )
            )

        return scenarios
