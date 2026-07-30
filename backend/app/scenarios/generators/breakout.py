"""Breakout Scenario Generator.

Generates Breakout scenarios when BOS or volatility expansion evidence is detected.
"""

from __future__ import annotations

from datetime import datetime, timezone
import uuid

from app.scenarios.generators.base import BaseScenarioGenerator
from app.shared.contracts.evidence import CompositeEvidenceSnapshot, EvidenceItem
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus, ScenarioType


from app.core import clock


class BreakoutGenerator(BaseScenarioGenerator):
    """Generates Breakout scenarios."""

    @property
    def generator_name(self) -> str:
        return "BreakoutGenerator"

    def generate_scenarios(
        self,
        symbol: str,
        timeframe: str,
        evidence_items: list[EvidenceItem],
        composite: CompositeEvidenceSnapshot | None = None,
    ) -> list[ScenarioItem]:
        scenarios: list[ScenarioItem] = []
        now = clock.now()

        bos_items = [
            e
            for e in evidence_items
            if "BOS" in e.name or "Break of Structure" in e.name
        ]
        vol_items = [
            e
            for e in evidence_items
            if "Volatility" in e.category or "Volatility" in e.name
        ]

        for bos in bos_items:
            direction = (
                bos.direction if bos.direction in ("Bullish", "Bearish") else "Bullish"
            )
            prob = round(min(0.80, (bos.strength * bos.confidence) / 10000.0 + 0.1), 2)
            scenarios.append(
                ScenarioItem(
                    id=str(uuid.uuid4()),
                    symbol=symbol,
                    timeframe=timeframe,
                    title=f"{direction} Breakout Expansion",
                    type=ScenarioType.BREAKOUT,
                    status=ScenarioStatus.ACTIVE,
                    probability=prob,
                    confidence=bos.confidence,
                    expected_move_percent=2.2,
                    expected_duration="1-4 hours",
                    trigger_conditions=[
                        "Candle close beyond key structural breakout level",
                        "Institutional volume expansion confirmed",
                    ],
                    invalidation_conditions=[
                        "Immediate reversal close back inside consolidation range",
                        "Breakout candle low/high breached in reverse",
                    ],
                    supporting_evidence=[bos.name] + [v.name for v in vol_items[:2]],
                    risk_level="High",
                    timestamp=now,
                )
            )

        return scenarios
