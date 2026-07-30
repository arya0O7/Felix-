"""Tests for tracing — verifies no-op fallback works."""

import pytest

from omnitrader.tracing.otel import get_tracer, is_tracing_enabled, _NoopTracer
from omnitrader.tracing.spans import (
    trace_agent,
    trace_analysis,
    trace_decision,
    trace_execution,
    trace_job,
    trace_policy,
)


class TestTracingFallback:

    def test_get_tracer_returns_something(self):
        tracer = get_tracer()
        assert tracer is not None

    def test_noop_span_context_manager(self):
        """No-op span works as context manager without error."""
        tracer = _NoopTracer()
        with tracer.start_as_current_span("test") as span:
            span.set_attribute("key", "value")
            span.add_event("something")


class TestSpanHelpers:

    def test_trace_analysis(self):
        with trace_analysis("AAPL", "cid-1") as span:
            pass  # no error

    def test_trace_agent(self):
        with trace_agent("technical", "AAPL") as span:
            pass

    def test_trace_decision(self):
        with trace_decision("AAPL") as span:
            pass

    def test_trace_execution(self):
        with trace_execution("AAPL", "BUY", 40) as span:
            pass

    def test_trace_policy(self):
        with trace_policy("AAPL", rule_count=5) as span:
            pass

    def test_trace_job(self):
        with trace_job("health_check") as span:
            pass
