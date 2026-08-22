import pytest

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
    ActivePosition,
    CommitteeVoteResult,
    ExecutionState,
    PortfolioState,
    RiskPolicyConfig,
)

# --------------- Shared helpers ---------------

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


def _make_context(**overrides):
    from app.shared.contracts.context import (
        ContextEfficiency,
        MarketContextSummary,
        ParticipationMetrics,
        RegimeClassification,
        SessionAnalysis,
        TrendQuality,
        VolatilityMetrics,
    )
    defaults = {
        "symbol": "EURUSD",
        "timeframe": "15m",
        "market_context": MarketContextSummary(
            regime="Strong Trend", confidence=85, session="London Session",
            volatility="Normal", trend_quality=80, efficiency=85,
            participation=75, overall_score=80,
        ),
        "regime_detail": RegimeClassification(
            regime="Strong Trend", confidence=85, evidence=["High momentum"],
        ),
        "session_detail": SessionAnalysis(
            session="London Session", utc_time="08:00",
            expected_liquidity="High", is_overlap=False,
        ),
        "volatility_detail": VolatilityMetrics(
            score=50, regime="Normal", atr_percentile=50.0,
            is_expanding=False, abnormal_volatility=False,
        ),
        "trend_quality_detail": TrendQuality(
            score=80, cleanliness="Good",
            momentum_persistence=75.0, explanation="Normal trend",
        ),
        "efficiency_detail": ContextEfficiency(
            state="Efficient", wick_body_ratio=1.1,
            gap_frequency=0.05, delivery_score=85,
        ),
        "participation_detail": ParticipationMetrics(
            score=75, relative_volume=1.2, classification="Moderate",
        ),
    }
    defaults.update(overrides)
    return MarketContextResponse(**defaults)


def _make_account(**overrides):
    defaults = {
        "balance": 100000.0, "equity": 100000.0, "free_margin": 90000.0,
        "daily_drawdown_pct": 1.0, "weekly_drawdown_pct": 2.0,
        "monthly_drawdown_pct": 3.0,
    }
    defaults.update(overrides)
    return AccountState(**defaults)


def _make_portfolio(**overrides):
    defaults = {
        "active_positions": [
            ActivePosition(
                symbol="GBPUSD", direction="LONG",
                position_size=0.1, entry_price=1.2700,
                current_price=1.2720, floating_pnl=20.0,
            ),
        ],
        "total_exposure_pct": 5.0,
    }
    defaults.update(overrides)
    return PortfolioState(**defaults)


def _make_execution(**overrides):
    defaults = {
        "broker_available": True, "latency_ms": 45.0,
        "current_spread_pips": 1.2, "is_news_blackout": False,
    }
    defaults.update(overrides)
    return ExecutionState(**defaults)


@pytest.fixture
def candidate():
    return _make_candidate()


@pytest.fixture
def context():
    return _make_context()


@pytest.fixture
def account():
    return _make_account()


@pytest.fixture
def portfolio():
    return _make_portfolio()


@pytest.fixture
def execution():
    return _make_execution()


@pytest.fixture
def policy():
    return RiskPolicyConfig()


# --------------- Portfolio Evaluator ---------------

def test_portfolio_evaluator_pass(candidate, context, account, portfolio, execution, policy):
    evaluator = PortfolioRiskEvaluator()
    vote = evaluator.evaluate(candidate, context, account, portfolio, execution, policy)
    assert vote.vote == CommitteeVoteResult.PASS


def test_portfolio_evaluator_veto(candidate, context, account, execution, policy):
    portfolio = _make_portfolio(total_exposure_pct=policy.max_account_exposure_pct + 1.0)
    evaluator = PortfolioRiskEvaluator()
    vote = evaluator.evaluate(candidate, context, account, portfolio, execution, policy)
    assert vote.vote == CommitteeVoteResult.VETO


# --------------- Position Evaluator ---------------

def test_position_evaluator_pass(candidate, context, account, portfolio, execution, policy):
    evaluator = PositionRiskEvaluator()
    vote = evaluator.evaluate(candidate, context, account, portfolio, execution, policy)
    assert vote.vote == CommitteeVoteResult.PASS


# --------------- Drawdown Evaluator ---------------

def test_drawdown_evaluator_pass(candidate, context, account, portfolio, execution, policy):
    evaluator = DrawdownRiskEvaluator()
    vote = evaluator.evaluate(candidate, context, account, portfolio, execution, policy)
    assert vote.vote == CommitteeVoteResult.PASS


def test_drawdown_evaluator_veto(candidate, context, portfolio, execution, policy):
    account = _make_account(daily_drawdown_pct=policy.max_daily_loss_pct + 1.0)
    evaluator = DrawdownRiskEvaluator()
    vote = evaluator.evaluate(candidate, context, account, portfolio, execution, policy)
    assert vote.vote == CommitteeVoteResult.VETO


# --------------- Market Evaluator ---------------

def test_market_evaluator_pass(candidate, context, account, portfolio, execution, policy):
    evaluator = MarketRiskEvaluator()
    vote = evaluator.evaluate(candidate, context, account, portfolio, execution, policy)
    assert vote.vote == CommitteeVoteResult.PASS


# --------------- Volatility Evaluator ---------------

def test_volatility_evaluator_pass(candidate, context, account, portfolio, execution, policy):
    evaluator = VolatilityRiskEvaluator()
    vote = evaluator.evaluate(candidate, context, account, portfolio, execution, policy)
    assert vote.vote == CommitteeVoteResult.PASS


# --------------- Liquidity Evaluator ---------------

def test_liquidity_evaluator_pass(candidate, context, account, portfolio, execution, policy):
    evaluator = LiquidityRiskEvaluator()
    vote = evaluator.evaluate(candidate, context, account, portfolio, execution, policy)
    assert vote.vote == CommitteeVoteResult.PASS


# --------------- Correlation Evaluator ---------------

def test_correlation_evaluator_pass(candidate, context, account, portfolio, execution, policy):
    evaluator = CorrelationRiskEvaluator()
    vote = evaluator.evaluate(candidate, context, account, portfolio, execution, policy)
    # GBPUSD shares currency with EURUSD, same direction → CONDITIONAL
    assert vote.vote in (CommitteeVoteResult.PASS, CommitteeVoteResult.CONDITIONAL)


# --------------- Execution Evaluator ---------------

def test_execution_evaluator_pass(candidate, context, account, portfolio, execution, policy):
    evaluator = ExecutionRiskEvaluator()
    vote = evaluator.evaluate(candidate, context, account, portfolio, execution, policy)
    assert vote.vote == CommitteeVoteResult.PASS


def test_execution_evaluator_veto(candidate, context, account, portfolio, policy):
    execution = _make_execution(is_news_blackout=True)
    evaluator = ExecutionRiskEvaluator()
    vote = evaluator.evaluate(candidate, context, account, portfolio, execution, policy)
    assert vote.vote == CommitteeVoteResult.VETO
