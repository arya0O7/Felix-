"""Tests for DecisionTraceGenerator."""

import pytest

from app.audit.trace_generator import DecisionTraceGenerator


def test_decision_trace_generator_completeness():
    gen = DecisionTraceGenerator()

    trace = gen.generate_trace(
        decision_id="dec-100",
        symbol="EURUSD",
        timeframe="M15",
        direction="Bullish",
        candidate_id="cand-100",
    )

    assert trace is not None
    assert trace.decision_id == "dec-100"
    assert len(trace.steps) == 11
    assert trace.trace_complete is True
    assert trace.steps[0].engine_name == "MarketDataPlatform"
    assert trace.steps[-2].engine_name == "RiskCommittee"
    assert trace.steps[-1].engine_name == "ExecutionPlatform"
