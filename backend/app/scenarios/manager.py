"""Scenario Manager.

Maintains active scenarios in memory per symbol and timeframe.
Supports:
  - Creating scenarios
  - Merging duplicate scenarios
  - Updating probabilities & confidence
  - Archiving invalid or expired scenarios
  - Ranking scenarios
"""

from __future__ import annotations

import logging
from collections import defaultdict

from app.scenarios.lifecycle import ScenarioLifecycleManager
from app.scenarios.ranking import ScenarioRanker
from app.scenarios.timeline import ScenarioTimeline
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus

logger = logging.getLogger(__name__)


class ScenarioManager:
    """Manages scenario lifecycle, updates, deduplication, and ranking."""

    def __init__(
        self,
        ranker: ScenarioRanker | None = None,
        lifecycle: ScenarioLifecycleManager | None = None,
        timeline: ScenarioTimeline | None = None,
    ) -> None:
        self.ranker = ranker or ScenarioRanker()
        self.lifecycle = lifecycle or ScenarioLifecycleManager()
        self.timeline = timeline or ScenarioTimeline()
        self._scenarios: dict[tuple[str, str], dict[str, ScenarioItem]] = (
            defaultdict(dict)
        )

    def add_scenarios(
        self, symbol: str, timeframe: str, new_scenarios: list[ScenarioItem]
    ) -> tuple[list[ScenarioItem], list[ScenarioItem]]:
        """Add new scenarios or merge duplicates."""
        scope = (symbol, timeframe)
        created: list[ScenarioItem] = []
        updated: list[ScenarioItem] = []

        for scenario in new_scenarios:
            existing_match = None
            for s in self._scenarios[scope].values():
                if s.title == scenario.title and s.status in (
                    ScenarioStatus.CREATED,
                    ScenarioStatus.ACTIVE,
                ):
                    existing_match = s
                    break

            if existing_match:
                merged_data = existing_match.model_dump()
                merged_data["probability"] = scenario.probability
                merged_data["confidence"] = max(
                    existing_match.confidence, scenario.confidence
                )
                combined_ev = (
                    existing_match.supporting_evidence + scenario.supporting_evidence
                )
                merged_data["supporting_evidence"] = list(set(combined_ev))
                merged_item = ScenarioItem(**merged_data)
                self._scenarios[scope][existing_match.id] = merged_item
                updated.append(merged_item)

                self.timeline.record_event(
                    scenario_id=existing_match.id,
                    symbol=symbol,
                    timeframe=timeframe,
                    event_type="UPDATED",
                    old_status=existing_match.status,
                    new_status=existing_match.status,
                    old_probability=existing_match.probability,
                    new_probability=scenario.probability,
                    reason="Updated probability and merged evidence",
                )
            else:
                self._scenarios[scope][scenario.id] = scenario
                created.append(scenario)

                self.timeline.record_event(
                    scenario_id=scenario.id,
                    symbol=symbol,
                    timeframe=timeframe,
                    event_type="CREATED",
                    old_status=None,
                    new_status=scenario.status,
                    old_probability=None,
                    new_probability=scenario.probability,
                    reason=f"Created scenario '{scenario.title}'",
                )

        return created, updated

    def update_status(
        self,
        symbol: str,
        timeframe: str,
        scenario_id: str,
        new_status: ScenarioStatus | str,
        reason: str = "",
    ) -> ScenarioItem | None:
        """Update lifecycle status of a scenario."""
        scope = (symbol, timeframe)
        existing = self._scenarios[scope].get(scenario_id)
        if not existing:
            return None

        updated = self.lifecycle.transition(existing, new_status, reason)
        self._scenarios[scope][scenario_id] = updated

        self.timeline.record_event(
            scenario_id=scenario_id,
            symbol=symbol,
            timeframe=timeframe,
            event_type=f"STATUS_{new_status.upper()}",
            old_status=existing.status,
            new_status=new_status,
            old_probability=existing.probability,
            new_probability=existing.probability,
            reason=reason or f"Status changed to {new_status}",
        )

        return updated

    def get_active_scenarios(self, symbol: str, timeframe: str) -> list[ScenarioItem]:
        """Get active scenarios sorted by rank score."""
        scope = (symbol, timeframe)
        active = [
            s
            for s in self._scenarios[scope].values()
            if s.status in (ScenarioStatus.ACTIVE, ScenarioStatus.CREATED)
        ]
        return self.ranker.rank_scenarios(active)

    def get_all_scenarios(self, symbol: str, timeframe: str) -> list[ScenarioItem]:
        """Get all registered scenarios for symbol/timeframe."""
        scope = (symbol, timeframe)
        return list(self._scenarios[scope].values())
