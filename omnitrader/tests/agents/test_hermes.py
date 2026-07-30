from datetime import datetime
from omnitrader.agents.hermes import HermesAgent
from omnitrader.core.types import AgentRole, Direction
from omnitrader.schemas.models import MarketSnapshot


def test_hermes_agent_initialization():
    agent = HermesAgent()
    assert agent.role == AgentRole.HERMES_PLANNER
    assert agent.weight == 1.0
    assert "Hermes" in agent.system_prompt


def test_hermes_agent_build_prompt():
    agent = HermesAgent()
    snapshot = MarketSnapshot(
        ticker="AAPL",
        current_price=150.0,
        prev_close=149.0,
        fetched_at=datetime.utcnow(),
    )
    indicators = {
        "rsi_14": 45.0,
        "macd_bullish_cross": True,
    }
    lessons = "Avoid buying overbought setups. Maintain position limits."
    specialist_insights = "[TECHNICAL Agent] Direction: BUY, Confidence: 0.8"

    prompt = agent.build_prompt(
        snapshot=snapshot,
        indicators=indicators,
        lessons=lessons,
        specialist_insights=specialist_insights,
    )

    assert "AAPL" in prompt
    assert "Avoid buying overbought setups" in prompt
    assert "[TECHNICAL Agent]" in prompt
    assert "RSI (14): 45.0" in prompt


def test_hermes_agent_parse_response():
    agent = HermesAgent()
    response_text = (
        "Based on previous setups, we recommend buying. "
        "Direction: BUY\n"
        "Confidence: 0.85\n"
        "Key Factors:\n"
        "- MACD bullish cross confirmed\n"
        "- Strong fundamentals"
    )

    snapshot = MarketSnapshot(
        ticker="AAPL",
        current_price=150.0,
        prev_close=149.0,
        fetched_at=datetime.utcnow(),
    )

    output = agent._parse_response(response_text, snapshot, "test-corr-id")

    assert output.direction == Direction.BUY
    assert output.confidence == 0.85
    assert len(output.key_factors) == 2
    assert "MACD bullish cross confirmed" in output.key_factors
