"""Scenario Ranker.

Ranks market scenarios using configurable weighted criteria:
  - Probability & Confidence
  - Supporting evidence volume & quality
  - Risk level
  - Freshness (recency)
"""

from __future__ import annotations

import logging

from app.shared.contracts.scenario import ScenarioItem, ScenarioRankingCriteria

logger = logging.getLogger(__name__)


class ScenarioRanker:
    """Calculates weighted rank score and orders scenarios objectively."""

    def __init__(self, criteria: ScenarioRankingCriteria | None = None) -> None:
        self.criteria = criteria or ScenarioRankingCriteria()

    def score_scenario(self, scenario: ScenarioItem) -> float:
        """Calculate single scenario rank score (0.0 to 100.0)."""
        # Base probability contribution (0-1.0 mapped to 0-40)
        prob_score = scenario.probability * 40.0

        # Confidence contribution (0-100 mapped to 0-30)
        conf_score = (scenario.confidence / 100.0) * 30.0

        # Evidence count contribution (max 15 pts)
        ev_score = min(15.0, len(scenario.supporting_evidence) * 3.0)

        # Risk factor adjustment (Low=15, Medium=10, High=5, Extreme=0)
        risk_map = {"Low": 15.0, "Medium": 10.0, "High": 5.0, "Extreme": 0.0}
        risk_score = risk_map.get(scenario.risk_level, 10.0)

        total = prob_score + conf_score + ev_score + risk_score
        return round(total, 2)

    def rank_scenarios(self, scenarios: list[ScenarioItem]) -> list[ScenarioItem]:
        """Rank scenarios descending by rank score."""
        return sorted(scenarios, key=self.score_scenario, reverse=True)
