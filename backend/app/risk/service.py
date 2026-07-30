"""Risk Service."""

import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.events.bus import EventBus
from app.risk.engine import RiskEngine
from app.risk.policy import RiskPolicyEngine
from app.risk.repository import RiskRepository
from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.decision import TradeCandidate
from app.shared.contracts.events import DomainEventType, EventPayload
from app.shared.contracts.risk import (
    AccountState,
    ExecutionState,
    PortfolioState,
    RiskApprovalObject,
    RiskApprovalStatus,
    RiskPolicyConfig,
)

logger = logging.getLogger(__name__)


class RiskService:
    """Application service for the Institutional Risk Committee."""

    def __init__(self, session: AsyncSession, event_bus: EventBus):
        self.repository = RiskRepository(session)
        self.policy_engine = RiskPolicyEngine(self.repository)
        self.engine = RiskEngine(self.policy_engine)
        self.event_bus = event_bus

    async def get_active_policy(self) -> RiskPolicyConfig:
        """Get the current risk policy configuration."""
        return await self.policy_engine.get_active_policy()
        
    async def update_policy(self, policy: RiskPolicyConfig) -> RiskPolicyConfig:
        """Update the active risk policy configuration."""
        await self.repository.save_policy(policy)
        return policy
        
    async def get_latest_approval(self, symbol: str | None = None) -> RiskApprovalObject | None:
        """Get the latest risk approval."""
        return await self.repository.get_latest_approval(symbol)

    async def evaluate_candidate(
        self,
        candidate: TradeCandidate,
        context: MarketContextResponse,
        account: AccountState | None = None,
        portfolio: PortfolioState | None = None,
        execution: ExecutionState | None = None,
    ) -> RiskApprovalObject:
        """
        Evaluate a trade candidate through the Risk Committee.
        If account/portfolio/execution state are not provided, uses mocked default states.
        """
        
        # In a real system, these would be fetched from live Account/Execution Engines.
        # Since those are not built yet, we mock them with defaults if not provided.
        if account is None:
            account = AccountState(
                balance=100000.0,
                equity=100000.0,
                free_margin=100000.0,
                daily_drawdown_pct=0.0,
                weekly_drawdown_pct=0.0,
                monthly_drawdown_pct=0.0,
            )
            
        if portfolio is None:
            portfolio = PortfolioState()
            
        if execution is None:
            execution = ExecutionState()
            
        # Run through the Risk Engine
        approval = await self.engine.evaluate_trade_candidate(
            candidate=candidate,
            context=context,
            account=account,
            portfolio=portfolio,
            execution=execution,
        )
        
        # Persist the result
        await self.repository.save_approval(approval)
        
        # Publish event
        if approval.status in [RiskApprovalStatus.APPROVED, RiskApprovalStatus.CONDITIONAL_APPROVAL]:
            event_type = DomainEventType.TRADE_APPROVED
        else:
            event_type = DomainEventType.TRADE_REJECTED
            
        await self.event_bus.publish(
            EventPayload(
                event_type=event_type,
                symbol=candidate.symbol,
                timeframe=candidate.timeframe,
                data=approval.model_dump(mode="json"),
            )
        )
        
        return approval
