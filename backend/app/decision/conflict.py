"""Decision Conflict Resolver.

Evaluates evidence and scenario directional alignment, counts supporting vs conflicting
evidence, and resolves competing scenario preferences with explainable reasons.
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from app.shared.contracts.evidence import EvidenceItem
from app.shared.contracts.scenario import ScenarioItem

logger = logging.getLogger(__name__)


class DecisionConflictResolver:
    """Resolves evidence and scenario conflicts."""

    def analyze_evidence_alignment(
        self,
        target_scenario: ScenarioItem,
        evidence_items: Sequence[EvidenceItem],
    ) -> tuple[int, int, list[str]]:
        """Analyze supporting vs conflicting evidence relative to target scenario."""
        supporting = 0
        conflicting = 0
        explanations: list[str] = []

        has_bull = (
            "Bullish" in target_scenario.title
            or "Expansion" in target_scenario.title
        )
        sc_dir = "Bullish" if has_bull else "Bearish"

        for item in evidence_items:
            if item.direction == "Neutral":
                supporting += 1
                explanations.append(f"Context evidence: {item.name}")
            elif item.direction == sc_dir:
                supporting += 1
                explanations.append(f"Supporting: {item.name}")
            else:
                conflicting += 1
                explanations.append(f"Conflicting: {item.name}")

        return supporting, conflicting, explanations
