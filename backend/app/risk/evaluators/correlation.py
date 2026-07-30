"""Correlation Risk Evaluator."""

from app.risk.evaluators.base import BaseRiskEvaluator
from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.decision import TradeCandidate
from app.shared.contracts.risk import (
    AccountState,
    CommitteeVote,
    CommitteeVoteResult,
    ExecutionState,
    PortfolioState,
    RiskPolicyConfig,
)


class CorrelationRiskEvaluator(BaseRiskEvaluator):
    """Evaluates exposure to highly correlated assets."""

    @property
    def name(self) -> str:
        return "CorrelationRisk"

    def evaluate(
        self,
        candidate: TradeCandidate,
        context: MarketContextResponse,
        account: AccountState,
        portfolio: PortfolioState,
        execution: ExecutionState,
        policy: RiskPolicyConfig,
    ) -> CommitteeVote:
        
        # In a real system, we'd look up a correlation matrix for active positions vs the candidate.
        # For this prototype, we'll implement a basic check that simply groups major assets (e.g., USD pairs).
        
        candidate_base = candidate.symbol[:3]
        candidate_quote = candidate.symbol[3:6]
        
        correlated_count = 0
        
        for pos in portfolio.active_positions:
            pos_base = pos.symbol[:3]
            pos_quote = pos.symbol[3:6]
            
            # Very naive correlation check based on currency components
            if (candidate_base == pos_base or candidate_base == pos_quote or 
                candidate_quote == pos_base or candidate_quote == pos_quote):
                # Check if direction aligns with correlation risk
                if candidate.direction == pos.direction:
                    correlated_count += 1
                    
        # If we have 2 or more correlated open positions, we might flag it.
        # But policy limits maximum correlation. We'll use a simplified threshold here.
        if correlated_count >= 2:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.FAIL,
                score=40.0,
                reason=f"High correlation risk: {correlated_count} active positions share base/quote currency with same direction.",
            )
            
        if correlated_count == 1:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.CONDITIONAL,
                score=70.0,
                reason=f"Moderate correlation risk: {correlated_count} active position shares currency components.",
            )
            
        return CommitteeVote(
            committee=self.name,
            vote=CommitteeVoteResult.PASS,
            score=100.0,
            reason="No significant correlation with active positions detected.",
        )
