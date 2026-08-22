import pytest

from app.risk.engine import RiskEngine
from app.shared.contracts.context import (
    MarketContextResponse,
)
from app.shared.contracts.decision import TradeCandidate
from app.shared.contracts.risk import (
    AccountState,
    ExecutionState,
    PortfolioState,
    RiskApprovalStatus,
)

# --------------- Helpers ---------------

def _make_candidate(**overrides):
    defaults = {
        "candidate_id": "test-123",
        "symbol": "EURUSD",
        "timeframe": "15m",
        "direction": "Bullish",
        "scenario_title": "Test Scenario",
        "entry_zone": "Order Block 1.1000",
        "invalidation_price": 1.0950,
        "target_price": 1.1100,
        "risk_reward_ratio": 2.0,
    }
    defaults.update(overrides)
    return TradeCandidate(**defaults)


def _make_context():
    from app.shared.contracts.context import (
        ContextEfficiency,
        MarketContextSummary,
        ParticipationMetrics,
        RegimeClassification,
        SessionAnalysis,
        TrendQuality,
        VolatilityMetrics,
    )
    return MarketContextResponse(
        symbol="EURUSD",
        timeframe="15m",
        market_context=MarketContextSummary(
            regime="Strong Trend", confidence=85, session="London Session",
            volatility="Normal", trend_quality=80, efficiency=85,
            participation=75, overall_score=80,
        ),
        regime_detail=RegimeClassification(
            regime="Strong Trend", confidence=85, evidence=["High momentum"],
        ),
        session_detail=SessionAnalysis(
            session="London Session", utc_time="08:00",
            expected_liquidity="High", is_overlap=False,
        ),
        volatility_detail=VolatilityMetrics(
            score=50, regime="Normal", atr_percentile=50.0,
            is_expanding=False, abnormal_volatility=False,
        ),
        trend_quality_detail=TrendQuality(
            score=80, cleanliness="Good",
            momentum_persistence=75.0, explanation="Normal trend",
        ),
        efficiency_detail=ContextEfficiency(
            state="Efficient", wick_body_ratio=1.1,
            gap_frequency=0.05, delivery_score=85,
        ),
        participation_detail=ParticipationMetrics(
            score=75, relative_volume=1.2, classification="Moderate",
        ),
    )


@pytest.fixture
def candidate():
    return _make_candidate()


@pytest.fixture
def context():
    return _make_context()


@pytest.fixture
def account():
    return AccountState(
        balance=100000.0, equity=100000.0,
        free_margin=90000.0, daily_drawdown_pct=1.0,
        weekly_drawdown_pct=2.0, monthly_drawdown_pct=3.0,
    )


@pytest.fixture
def portfolio():
    return PortfolioState()


@pytest.fixture
def execution():
    return ExecutionState()


# --------------- Tests ---------------

@pytest.mark.asyncio
async def test_risk_engine_approve(candidate, context, account, portfolio, execution):
    engine = RiskEngine()
    approval = await engine.evaluate_trade_candidate(
        candidate=candidate, context=context,
        account=account, portfolio=portfolio, execution=execution,
    )
    assert approval.status == RiskApprovalStatus.APPROVED
    assert len(approval.committee_votes) == 8


@pytest.mark.asyncio
async def test_risk_engine_veto(candidate, context, account, portfolio):
    engine = RiskEngine()
    # Create a new execution with broker unavailable — frozen models can't be mutated
    execution = ExecutionState(broker_available=False)
    approval = await engine.evaluate_trade_candidate(
        candidate=candidate, context=context,
        account=account, portfolio=portfolio, execution=execution,
    )
    assert approval.status == RiskApprovalStatus.REJECTED
    assert approval.approved_position_size == 0.0
