"""Risk Committee Orchestrator."""

from app.risk.evaluators import (
    CorrelationRiskEvaluator,
    DrawdownRiskEvaluator,
    ExecutionRiskEvaluator,
    LiquidityRiskEvaluator,
    MarketRiskEvaluator,
    PortfolioRiskEvaluator,
    PositionRiskEvaluator,
    VolatilityRiskEvaluator,
)
from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.decision import TradeCandidate
from app.shared.contracts.risk import (
    AccountState,
    CommitteeVote,
    ExecutionState,
    PortfolioState,
    RiskPolicyConfig,
)


class RiskCommittee:
    """Orchestrates independent risk evaluators and aggregates votes."""
    
    def __init__(self):
        self.evaluators = [
            PortfolioRiskEvaluator(),
            PositionRiskEvaluator(),
            DrawdownRiskEvaluator(),
            MarketRiskEvaluator(),
            VolatilityRiskEvaluator(),
            LiquidityRiskEvaluator(),
            CorrelationRiskEvaluator(),
            ExecutionRiskEvaluator(),
        ]
        
    def evaluate_candidate(
        self,
        candidate: TradeCandidate,
        context: MarketContextResponse,
        account: AccountState,
        portfolio: PortfolioState,
        execution: ExecutionState,
        policy: RiskPolicyConfig,
    ) -> list[CommitteeVote]:
        """Pass the candidate and context to all evaluators."""
        votes = []
        for evaluator in self.evaluators:
            vote = evaluator.evaluate(
                candidate=candidate,
                context=context,
                account=account,
                portfolio=portfolio,
                execution=execution,
                policy=policy,
            )
            votes.append(vote)
        return votes
