"""Compression & Expansion Scenario Generator.

Generates Compression & Expansion scenarios based on volatility state evidence.
"""

from __future__ import annotations

from datetime import datetime, timezone
import uuid

from app.scenarios.generators.base import BaseScenarioGenerator
from app.shared.contracts.evidence import CompositeEvidenceSnapshot, EvidenceItem
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus, ScenarioType


from app.core import clock


class CompressionExpansionGenerator(BaseScenarioGenerator):
    """Generates Volatility Compression and Expansion scenarios."""

    @property
    def generator_name(self) -> str:
        return "CompressionExpansionGenerator"

    def generate_scenarios(
        self,
        symbol: str,
        timeframe: str,
        evidence_items: list[EvidenceItem],
        composite: CompositeEvidenceSnapshot | None = None,
    ) -> list[ScenarioItem]:
        scenarios: list[ScenarioItem] = []
        now = clock.now()

        vol_evidence = [
            e
            for e in evidence_items
            if "Volatility" in e.name or "Participation" in e.category
        ]

        for vol in vol_evidence:
            has_expansion = (
                "High" in vol.name
                or "Extreme" in vol.name
                or "Institutional Heavy" in vol.name
            )
            if has_expansion:
                scenarios.append(
                    ScenarioItem(
                        id=str(uuid.uuid4()),
                        symbol=symbol,
                        timeframe=timeframe,
                        title=f"Volatility Expansion Phase on {timeframe}",
                        type=ScenarioType.EXPANSION,
                        status=ScenarioStatus.ACTIVE,
                        probability=0.72,
                        confidence=85,
                        expected_move_percent=2.5,
                        expected_duration="1-3 hours",
                        trigger_conditions=[
                            "ATR percentile > 75%",
                            "Candle body expansion relative to average",
                        ],
                        invalidation_conditions=[
                            "Rapid decline in trading volume and ATR contraction",
                        ],
                        supporting_evidence=[vol.name],
                        risk_level="High",
                        timestamp=now,
                    )
                )

        return scenarios
