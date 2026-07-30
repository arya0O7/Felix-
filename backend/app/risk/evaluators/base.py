"""Base Risk Evaluator interface."""

from abc import ABC, abstractmethod

from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.decision import TradeCandidate
from app.shared.contracts.risk import (
    AccountState,
    CommitteeVote,
    ExecutionState,
    PortfolioState,
    RiskPolicyConfig,
)


class BaseRiskEvaluator(ABC):
    """Abstract base class for all risk committee evaluators."""

    @property
    @abstractmethod
    def name(self) -> str:
        """Name of the risk evaluator."""
        pass

    @abstractmethod
    def evaluate(
        self,
        candidate: TradeCandidate,
        context: MarketContextResponse,
        account: AccountState,
        portfolio: PortfolioState,
        execution: ExecutionState,
        policy: RiskPolicyConfig,
    ) -> CommitteeVote:
        """Evaluate the trade candidate and return a vote."""
        pass
