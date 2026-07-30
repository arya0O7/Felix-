"""Tests for Scenario Generators."""

from datetime import datetime, timezone

from app.scenarios.generators.breakout import BreakoutGenerator
from app.scenarios.generators.compression_expansion import (
    CompressionExpansionGenerator,
)
from app.scenarios.generators.failed_breakout import FailedBreakoutGenerator
from app.scenarios.generators.liquidity_sweep import LiquiditySweepGenerator
from app.scenarios.generators.pullback import PullbackGenerator
from app.scenarios.generators.range_continuation import RangeContinuationGenerator
from app.scenarios.generators.reversal import ReversalGenerator
from app.scenarios.generators.trend_continuation import (
    TrendContinuationGenerator,
)
from app.shared.contracts.evidence import CompositeEvidenceSnapshot, EvidenceItem
from app.shared.contracts.scenario import ScenarioType


def _make_evidence(
    name: str, cat: str, direction: str, str_val: int = 85
) -> EvidenceItem:
    return EvidenceItem(
        id="e1",
        category=cat,  # type: ignore[arg-type]
        name=name,
        direction=direction,  # type: ignore[arg-type]
        strength=str_val,
        confidence=90,
        weight=0.25,
        reason=f"Reason for {name}",
        timestamp=datetime.now(timezone.utc),
        timeframe="M15",
    )


class TestScenarioGenerators:
    def test_trend_continuation_generator(self):
        gen = TrendContinuationGenerator()
        e1 = _make_evidence(
            "Strong Bullish Trend Alignment", "MarketStructure", "Bullish"
        )
        e2 = _make_evidence("Bullish OB", "SmartMoney", "Bullish")

        comp = CompositeEvidenceSnapshot(
            symbol="XAUUSD",
            timeframe="M15",
            bullish_score=75,
            bearish_score=20,
            neutral_score=10,
            active_evidence=2,
            top_evidence=[e1, e2],
            timestamp=datetime.now(timezone.utc),
        )

        res = gen.generate_scenarios("XAUUSD", "M15", [e1, e2], comp)
        assert len(res) >= 1
        assert any(s.type == ScenarioType.TREND_CONTINUATION for s in res)
        assert any(s.probability >= 0.60 for s in res)

    def test_breakout_generator(self):
        gen = BreakoutGenerator()
        bos_name = "Confirmed Bullish Break of Structure (BOS)"
        e1 = _make_evidence(bos_name, "MarketStructure", "Bullish")
        res = gen.generate_scenarios("XAUUSD", "M15", [e1])
        assert len(res) == 1
        assert res[0].type == ScenarioType.BREAKOUT

    def test_pullback_generator(self):
        gen = PullbackGenerator()
        e1 = _make_evidence("Discount Zone Dealing Location", "SmartMoney", "Bullish")
        res = gen.generate_scenarios("XAUUSD", "M15", [e1])
        assert len(res) == 1
        assert res[0].type == ScenarioType.PULLBACK

    def test_reversal_generator(self):
        gen = ReversalGenerator()
        choch_name = "Structural CHoCH (Bullish -> Bearish)"
        e1 = _make_evidence(choch_name, "MarketStructure", "Bearish")
        res = gen.generate_scenarios("XAUUSD", "M15", [e1])
        assert len(res) == 1
        assert res[0].type == ScenarioType.REVERSAL

    def test_liquidity_sweep_generator(self):
        gen = LiquiditySweepGenerator()
        e1 = _make_evidence("Liquidity Sweep (Sell-side)", "SmartMoney", "Bullish")
        res = gen.generate_scenarios("XAUUSD", "M15", [e1])
        assert len(res) == 1
        assert res[0].type == ScenarioType.LIQUIDITY_SWEEP

    def test_range_continuation_generator(self):
        gen = RangeContinuationGenerator()
        e1 = _make_evidence("Low Volatility Squeeze", "MarketContext", "Neutral")
        comp = CompositeEvidenceSnapshot(
            symbol="XAUUSD",
            timeframe="M15",
            bullish_score=20,
            bearish_score=20,
            neutral_score=60,
            active_evidence=1,
            top_evidence=[e1],
            timestamp=datetime.now(timezone.utc),
        )
        res = gen.generate_scenarios("XAUUSD", "M15", [e1], comp)
        assert len(res) == 1
        assert res[0].type == ScenarioType.RANGE_CONTINUATION

    def test_failed_breakout_generator(self):
        gen = FailedBreakoutGenerator()
        e1 = _make_evidence("Sweep", "SmartMoney", "Bullish")
        e2 = _make_evidence("Order Block", "SmartMoney", "Bullish")
        res = gen.generate_scenarios("XAUUSD", "M15", [e1, e2])
        assert len(res) == 1
        assert res[0].type == ScenarioType.FAILED_BREAKOUT

    def test_compression_expansion_generator(self):
        gen = CompressionExpansionGenerator()
        e1 = _make_evidence("Volatility State: High", "MarketContext", "Neutral")
        res = gen.generate_scenarios("XAUUSD", "M15", [e1])
        assert len(res) == 1
        assert res[0].type == ScenarioType.EXPANSION
