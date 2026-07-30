"""Base Scenario Generator Plugin Interface.

Defines abstract base class for scenario generator modules.
Allows future scenario plugins to be registered seamlessly.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.shared.contracts.evidence import CompositeEvidenceSnapshot, EvidenceItem
from app.shared.contracts.scenario import ScenarioItem


class BaseScenarioGenerator(ABC):
    """Abstract base scenario generator plugin."""

    @property
    @abstractmethod
    def generator_name(self) -> str:
        """Name of the scenario generator plugin."""
        pass

    @abstractmethod
    def generate_scenarios(
        self,
        symbol: str,
        timeframe: str,
        evidence_items: list[EvidenceItem],
        composite: CompositeEvidenceSnapshot | None = None,
    ) -> list[ScenarioItem]:
        """Generate plausible market scenario objects based on available evidence."""
        pass
