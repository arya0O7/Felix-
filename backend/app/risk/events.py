"""Risk Event Handlers."""

import logging

from app.events.bus import EventBus
from app.risk.service import RiskService
from app.shared.contracts.context import MarketContextResponse
from app.shared.contracts.decision import TradeCandidate
from app.shared.contracts.events import DomainEventType, EventPayload

logger = logging.getLogger(__name__)


async def handle_trade_candidate_created(payload: EventPayload, risk_service: RiskService) -> None:
    """Handle TRADE_CANDIDATE_CREATED event."""
    try:
        data = payload.data
        
        # Deserialize candidate
        candidate = TradeCandidate.model_validate(data.get("candidate"))
        
        # In a real system, we'd query the Market Context Engine for the current context.
        # Since this is an event handler without direct access to ContextService, 
        # we expect the payload to either contain the context, or we'd fetch it via a facade.
        # For simplicity, we assume context is injected or we pass a mock if missing.
        # For this prototype, we'll extract context from payload if present, or create a dummy one.
        context_data = data.get("context")
        if context_data:
            context = MarketContextResponse.model_validate(context_data)
        else:
            # We must gracefully handle missing context in event payload by mocking it
            # since the Decision Engine may not attach it directly to the event.
            # Real implementation would query the Context Database here.
            # To avoid complex dependencies in the prototype, we mock.
            from app.shared.contracts.context import (
                MarketContextSummary,
                RegimeClassification,
                SessionAnalysis,
                VolatilityMetrics,
                TrendQuality,
                ContextEfficiency,
                ParticipationMetrics,
            )
            context = MarketContextResponse(
                symbol=candidate.symbol,
                timeframe=candidate.timeframe,
                market_context=MarketContextSummary(
                    regime="Strong Trend",
                    confidence=85,
                    session="London Session",
                    volatility="Normal",
                    trend_quality=80,
                    efficiency=85,
                    participation=75,
                    overall_score=80,
                ),
                regime_detail=RegimeClassification(
                    regime="Strong Trend",
                    confidence=85,
                    evidence=["High momentum"],
                ),
                session_detail=SessionAnalysis(
                    session="London Session",
                    utc_time="08:00",
                    expected_liquidity="High",
                    is_overlap=False,
                ),
                volatility_detail=VolatilityMetrics(
                    score=50,
                    regime="Normal",
                    atr_percentile=50.0,
                    is_expanding=False,
                    abnormal_volatility=False,
                ),
                trend_quality_detail=TrendQuality(
                    score=80,
                    cleanliness="Good",
                    momentum_persistence=75.0,
                    explanation="Normal trend",
                ),
                efficiency_detail=ContextEfficiency(
                    state="Efficient",
                    wick_body_ratio=1.1,
                    gap_frequency=0.05,
                    delivery_score=85,
                ),
                participation_detail=ParticipationMetrics(
                    score=75,
                    relative_volume=1.2,
                    classification="Moderate",
                ),
            )
            
        await risk_service.evaluate_candidate(candidate=candidate, context=context)
        logger.info(f"Evaluated Trade Candidate {candidate.candidate_id} through Risk Committee.")
        
    except Exception as e:
        logger.exception(f"Error handling TRADE_CANDIDATE_CREATED event: {e}")


def register_risk_event_handlers(event_bus: EventBus, risk_service: RiskService) -> None:
    """Register all risk engine event handlers."""
    event_bus.subscribe(
        DomainEventType.TRADE_CANDIDATE_CREATED,
        lambda payload: handle_trade_candidate_created(payload, risk_service),
    )
