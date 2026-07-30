"""Execution Risk Evaluator."""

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


class ExecutionRiskEvaluator(BaseRiskEvaluator):
    """Evaluates broker availability, latency, and order routing readiness."""

    @property
    def name(self) -> str:
        return "ExecutionRisk"

    def evaluate(
        self,
        candidate: TradeCandidate,
        context: MarketContextResponse,
        account: AccountState,
        portfolio: PortfolioState,
        execution: ExecutionState,
        policy: RiskPolicyConfig,
    ) -> CommitteeVote:
        
        if not execution.broker_available:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.VETO,
                score=0.0,
                reason="Broker connection is unavailable. Order routing aborted.",
            )
            
        if execution.is_news_blackout:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.VETO,
                score=0.0,
                reason="News blackout window is currently active. Trading is suspended.",
            )
            
        if execution.latency_ms > 200.0:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.FAIL,
                score=30.0,
                reason=f"Broker latency ({execution.latency_ms}ms) is dangerously high.",
            )
            
        if execution.latency_ms > 100.0:
            return CommitteeVote(
                committee=self.name,
                vote=CommitteeVoteResult.CONDITIONAL,
                score=60.0,
                reason=f"Broker latency ({execution.latency_ms}ms) is elevated. Slippage risk increased.",
            )
            
        return CommitteeVote(
            committee=self.name,
            vote=CommitteeVoteResult.PASS,
            score=95.0,
            reason=f"Execution environment is stable. Latency: {execution.latency_ms}ms.",
        )
