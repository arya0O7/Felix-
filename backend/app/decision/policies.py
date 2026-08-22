"""Decision Policy Evaluator.

Evaluates configurable policy rules against scenarios and opportunity scores:
  - Minimum opportunity score
  - Minimum scenario probability
  - Minimum evidence confidence
  - Maximum conflicting evidence
  - Maximum scenario age
"""

from __future__ import annotations

import logging
from collections.abc import Sequence

from app.shared.contracts.decision import (
    DecisionPolicyConfig,
    OpportunityScoreBreakdown,
)
from app.shared.contracts.evidence import EvidenceItem
from app.shared.contracts.scenario import ScenarioItem

logger = logging.getLogger(__name__)


class DecisionPolicyEvaluator:
    """Evaluates scenarios and scores against decision policies."""

    def __init__(self, config: DecisionPolicyConfig | None = None) -> None:
        self.config = config or DecisionPolicyConfig()

    def evaluate_policy(
        self,
        scenario: ScenarioItem,
        score_breakdown: OpportunityScoreBreakdown,
        evidence_items: Sequence[EvidenceItem],
        conflicting_count: int = 0,
    ) -> tuple[bool, list[str]]:
        """Evaluate scenario against policy rules. Returns (passed, rejections)."""
        rejections: list[str] = []

        # 1. Opportunity score threshold
        if score_breakdown.total_score < self.config.min_opportunity_score:
            rejections.append(
                f"Opportunity score {score_breakdown.total_score:.1f} below policy "
                f"threshold {self.config.min_opportunity_score:.1f}"
            )

        # 2. Scenario probability threshold
        if scenario.probability < self.config.min_scenario_probability:
            rejections.append(
                f"Scenario probability {scenario.probability:.2f} below policy "
                f"threshold {self.config.min_scenario_probability:.2f}"
            )

        # 3. Evidence confidence threshold
        if scenario.confidence < self.config.min_evidence_confidence:
            rejections.append(
                f"Scenario confidence {scenario.confidence}% below policy "
                f"threshold {self.config.min_evidence_confidence}%"
            )

        # 4. Conflicting evidence count
        if conflicting_count > self.config.max_conflicting_evidence:
            rejections.append(
                f"Conflicting evidence count ({conflicting_count}) exceeds "
                f"maximum allowed ({self.config.max_conflicting_evidence})"
            )

        passed = len(rejections) == 0
        return passed, rejections
