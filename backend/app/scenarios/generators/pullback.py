"""Pullback Scenario Generator.

Generates Pullback scenarios when price trades into Discount/Premium dealing zones
or approaches fresh Order Blocks / FVGs.
"""

from __future__ import annotations

from datetime import datetime, timezone
import uuid

from app.scenarios.generators.base import BaseScenarioGenerator
from app.shared.contracts.evidence import CompositeEvidenceSnapshot, EvidenceItem
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus, ScenarioType


from app.core import clock


class PullbackGenerator(BaseScenarioGenerator):
    """Generates Pullback scenarios."""

    @property
    def generator_name(self) -> str:
        return "PullbackGenerator"

    def generate_scenarios(
        self,
        symbol: str,
        timeframe: str,
        evidence_items: list[EvidenceItem],
        composite: CompositeEvidenceSnapshot | None = None,
    ) -> list[ScenarioItem]:
        scenarios: list[ScenarioItem] = []
        now = clock.now()

        pd_items = [
            e
            for e in evidence_items
            if "Zone Dealing Location" in e.name
            or "Discount" in e.name
            or "Premium" in e.name
        ]
        ob_fvg_items = [
            e
            for e in evidence_items
            if "Order Block" in e.name or "Fair Value Gap" in e.name
        ]

        for pd in pd_items:
            direction = "Bullish" if "Discount" in pd.name else "Bearish"
            opposite = "Premium" if direction == "Bullish" else "Discount"
            prob = round(min(0.75, (pd.strength * pd.confidence) / 10000.0 + 0.1), 2)
            scenarios.append(
                ScenarioItem(
                    id=str(uuid.uuid4()),
                    symbol=symbol,
                    timeframe=timeframe,
                    title=f"Deep {direction} Pullback to {pd.name}",
                    type=ScenarioType.PULLBACK,
                    status=ScenarioStatus.ACTIVE,
                    probability=prob,
                    confidence=pd.confidence,
                    expected_move_percent=1.2,
                    expected_duration="2-8 hours",
                    trigger_conditions=[
                        f"Price mitigates key POI inside {pd.name}",
                        "Sub-structure shift on lower timeframe",
                    ],
                    invalidation_conditions=[
                        f"Full acceptance beyond opposite {opposite} boundary",
                        "Order block structural failure",
                    ],
                    supporting_evidence=[pd.name]
                    + [of.name for of in ob_fvg_items[:3]],
                    risk_level="Low",
                    timestamp=now,
                )
            )

        return scenarios
