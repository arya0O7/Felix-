"""Tests for ScenarioRanker."""

from datetime import datetime, timezone

from app.scenarios.ranking import ScenarioRanker
from app.shared.contracts.scenario import ScenarioItem, ScenarioStatus, ScenarioType


def _make_scenario(title: str, prob: float, conf: int, ev_count: int) -> ScenarioItem:
    return ScenarioItem(
        id=title,
        symbol="XAUUSD",
        timeframe="M15",
        title=title,
        type=ScenarioType.TREND_CONTINUATION,
        status=ScenarioStatus.ACTIVE,
        probability=prob,
        confidence=conf,
        expected_move_percent=1.5,
        expected_duration="2 hours",
        trigger_conditions=[],
        invalidation_conditions=[],
        supporting_evidence=[f"ev{i}" for i in range(ev_count)],
        risk_level="Medium",
        timestamp=datetime.now(timezone.utc),
    )


class TestScenarioRanker:
    def test_ranking_order(self):
        ranker = ScenarioRanker()
        s1 = _make_scenario("High Prob Scenario", 0.80, 90, 4)
        s2 = _make_scenario("Low Prob Scenario", 0.40, 60, 1)

        score1 = ranker.score_scenario(s1)
        score2 = ranker.score_scenario(s2)
        assert score1 > score2

        ranked = ranker.rank_scenarios([s2, s1])
        assert ranked[0].id == "High Prob Scenario"
