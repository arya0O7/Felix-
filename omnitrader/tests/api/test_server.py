from datetime import datetime
from unittest.mock import Mock

from fastapi.testclient import TestClient

from omnitrader.api import server
from omnitrader.core.types import AgentRole, Direction, PolicyDecision
from omnitrader.schemas.models import (
    AgentOutput,
    MarketSnapshot,
    PolicyResult,
    TradeDecision,
)


def _analysis_result():
    decision = TradeDecision(
        ticker="AAPL",
        direction=Direction.HOLD,
        confidence=0.75,
        reasoning="Balanced signals.",
    )
    return {
        "snapshot": MarketSnapshot(
            ticker="AAPL",
            current_price=100,
            prev_close=99,
            fetched_at=datetime.utcnow(),
        ),
        "agent_outputs": [
            AgentOutput(
                agent_role=AgentRole.TECHNICAL,
                ticker="AAPL",
                direction=Direction.HOLD,
                confidence=0.75,
                analysis="No clear edge.",
            )
        ],
        "decision": decision,
        "policy_result": PolicyResult(
            decision=PolicyDecision.APPROVED,
            original_trade=decision,
            explanation="All rules passed",
        ),
        "debate_history": [],
        "duration_ms": 1,
    }


class _FakeOrchestrator:
    def __init__(self):
        self.calls = 0

    def analyze(self, ticker):
        self.calls += 1
        return _analysis_result()


def test_health_endpoint():
    response = TestClient(server.app).get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_preview_never_executes_or_journals(monkeypatch):
    fake = _FakeOrchestrator()
    monkeypatch.setattr(server, "orchestrator", fake)
    execute = Mock()
    record = Mock()
    monkeypatch.setattr(server.paper_trader, "execute", execute)
    monkeypatch.setattr(server.memory, "record", record)

    response = TestClient(server.app).post("/api/preview/aapl")

    assert response.status_code == 200
    body = response.json()
    assert body["ticker"] == "AAPL"
    assert body["read_only"] is True
    assert body["executed"] is False
    assert body["journaled"] is False
    assert body["order"] is None
    assert fake.calls == 1
    execute.assert_not_called()
    record.assert_not_called()


def test_policy_dry_run_is_read_only():
    decision = TradeDecision(
        ticker="AAPL",
        direction=Direction.BUY,
        confidence=0.2,
    )

    response = TestClient(server.app).post(
        "/api/policy/dry-run",
        json={"decision": decision.model_dump(mode="json"), "context": {}},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["dry_run"] is True
    assert body["read_only"] is True
    assert body["policy"]["decision"] == "REJECTED"
    assert body["rules"][0]["status"] == "failed"
