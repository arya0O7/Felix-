"""Tests for DecisionPolicyEvaluator."""

from datetime import datetime, timezone

from app.decision.policies import DecisionPolicyEvaluator
from app.shared.contracts.decision import (
    DecisionPolicyConfig,
    OpportunityScoreBreakdown,
)
from app.shared.contracts.scenario import (
    ScenarioItem,
    ScenarioStatus,
    ScenarioType,
)


class TestDecisionPolicyEvaluator:
    def test_evaluate_policy_pass_and_fail(self):
        config = DecisionPolicyConfig(
            min_opportunity_score=75.0,
            min_scenario_probability=0.60,
        )
        evaluator = DecisionPolicyEvaluator(config)
        ts = datetime.now(timezone.utc)

        scenario = ScenarioItem(
            id="s1",
            symbol="XAUUSD",
            timeframe="M15",
            title="Bullish Breakout",
            type=ScenarioType.BREAKOUT,
            status=ScenarioStatus.ACTIVE,
            probability=0.75,
            confidence=85,
            expected_move_percent=2.0,
            expected_duration="2 hours",
            timestamp=ts,
        )

        pass_bd = OpportunityScoreBreakdown(
            evidence_quality_score=80,
            scenario_probability_score=75,
            market_structure_score=80,
            smart_money_score=80,
            market_regime_score=80,
            session_quality_score=80,
            volatility_score=80,
            timeframe_agreement_score=80,
            freshness_score=80,
            total_score=78.0,
        )

        passed, rejections = evaluator.evaluate_policy(scenario, pass_bd, [])
        assert passed is True
        assert len(rejections) == 0

        fail_bd = OpportunityScoreBreakdown(
            evidence_quality_score=50,
            scenario_probability_score=75,
            market_structure_score=50,
            smart_money_score=50,
            market_regime_score=50,
            session_quality_score=50,
            volatility_score=50,
            timeframe_agreement_score=50,
            freshness_score=50,
            total_score=65.0,
        )

        passed_fail, rejections_fail = evaluator.evaluate_policy(scenario, fail_bd, [])
        assert passed_fail is False
        assert len(rejections_fail) == 1
        assert "below policy threshold" in rejections_fail[0]
