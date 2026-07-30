"""Base strategy planner interface."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.shared.contracts.decision import TradeCandidate
from app.shared.contracts.strategy import StrategyItem


class BaseStrategyPlanner(ABC):
    """Abstract base class for all execution strategy planners."""

    @property
    @abstractmethod
    def planner_name(self) -> str:
        """Human-readable planner identifier."""
        pass

    @abstractmethod
    def plan(
        self,
        candidate: TradeCandidate,
        market_context: dict[str, Any] | None = None,
        scenarios: list[dict[str, Any]] | None = None,
        evidence: dict[str, Any] | None = None,
        current_price: float | None = None,
    ) -> StrategyItem | None:
        """Formulate a specific strategy plan from a trade candidate and market context."""
        pass
