"""Tests for TradeStoryGenerator."""

import pytest

from app.audit.story_generator import TradeStoryGenerator


def test_trade_story_generator():
    gen = TradeStoryGenerator()

    story = gen.generate_story(
        decision_id="dec-200",
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        context_data={"evidence_score": 88.0, "robustness": 91.0},
    )

    assert story is not None
    assert story.decision_id == "dec-200"
    assert "EURUSD" in story.market_summary
    assert "Bullish" in story.structural_analysis
    assert "Risk Committee" in story.full_narrative
