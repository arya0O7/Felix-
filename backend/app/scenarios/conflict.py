"""Scenario Conflict Resolver.

Detects conflicting market scenarios (e.g., Bullish Continuation vs Bearish Reversal),
ranks preferred scenario objectively, explains why one is preferred, and preserves
lower-probability alternatives without deletion.
"""

from __future__ import annotations

import logging

from app.scenarios.ranking import ScenarioRanker
from app.shared.contracts.scenario import ScenarioConflict, ScenarioItem

logger = logging.getLogger(__name__)


class ScenarioConflictResolver:
    """Detects and resolves conflicting market scenarios."""

    def __init__(self, ranker: ScenarioRanker | None = None) -> None:
        self.ranker = ranker or ScenarioRanker()

    def resolve_conflicts(
        self, scenarios: list[ScenarioItem]
    ) -> list[ScenarioConflict]:
        """Identify conflicts among active scenarios and generate rationale."""
        conflicts: list[ScenarioConflict] = []
        if len(scenarios) < 2:
            return conflicts

        ranked = self.ranker.rank_scenarios(scenarios)
        top = ranked[0]

        for comp in ranked[1:]:
            top_is_bullish = "Bullish" in top.title or "Expansion" in top.title
            comp_is_bearish = "Bearish" in comp.title or "Pullback" in comp.title

            top_is_bearish = "Bearish" in top.title
            comp_is_bullish = "Bullish" in comp.title

            is_conflict = (
                (top_is_bullish and comp_is_bearish)
                or (top_is_bearish and comp_is_bullish)
            )

            if is_conflict:
                conflict_type = "Directional Bias Contradiction"
                rationale = (
                    f"Scenario '{top.title}' (Prob: {top.probability:.2f}, "
                    f"Conf: {top.confidence}%) is preferred over '{comp.title}' "
                    f"(Prob: {comp.probability:.2f}, Conf: {comp.confidence}%) "
                    f"due to higher composite evidence alignment."
                )
                conflicts.append(
                    ScenarioConflict(
                        symbol=top.symbol,
                        timeframe=top.timeframe,
                        preferred_scenario_id=top.id,
                        preferred_title=top.title,
                        competing_scenario_id=comp.id,
                        competing_title=comp.title,
                        conflict_type=conflict_type,
                        preference_rationale=rationale,
                    )
                )

        return conflicts
