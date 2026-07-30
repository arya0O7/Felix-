"""Base interface for Digital Twin stress simulators."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.shared.contracts.digital_twin import DigitalTwinRunConfig
from app.shared.contracts.strategy import StrategyItem


class BaseSimulator(ABC):
    """Abstract base class for all stress testing simulators."""

    @property
    @abstractmethod
    def mode_name(self) -> str:
        """Name of the stress mode."""
        pass

    @abstractmethod
    def simulate(
        self,
        strategy: StrategyItem,
        config: DigitalTwinRunConfig,
        seed: int = 0,
    ) -> dict[str, Any]:
        """Execute a single simulation iteration for a strategy."""
        pass
