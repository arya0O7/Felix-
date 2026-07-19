from pathlib import Path

from omnitrader.core.types import Direction, PolicyDecision
from omnitrader.policy.engine import PolicyEngine
from omnitrader.schemas.models import TradeDecision


def _decision(confidence: float = 0.8) -> TradeDecision:
    return TradeDecision(
        ticker="AAPL",
        direction=Direction.BUY,
        confidence=confidence,
    )


def test_diagnose_returns_rule_level_results_without_mutating_decision(tmp_path: Path):
    policy_file = tmp_path / "policies.yaml"
    policy_file.write_text(
        "rules:\n"
        "  - name: Confidence\n"
        "    type: min_confidence\n"
        "    threshold: 0.9\n"
        "    enabled: true\n"
        "  - name: Disabled\n"
        "    type: max_trades_per_day\n"
        "    enabled: false\n"
    )
    engine = PolicyEngine(str(policy_file))
    decision = _decision()

    diagnostic = engine.diagnose(decision, {"trades_today": 0})

    assert diagnostic["result"].decision == PolicyDecision.REJECTED
    assert diagnostic["rules"][0]["status"] == "failed"
    assert diagnostic["rules"][0]["passed"] is False
    assert diagnostic["rules"][1]["status"] == "disabled"
    assert decision.confidence == 0.8


def test_policy_result_exposes_reason_compatibility_alias():
    result = PolicyEngine().evaluate(_decision(), {})

    assert result.reason == result.explanation
    assert result.model_dump(mode="json")["reason"] == result.explanation
