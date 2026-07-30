"""Distributed tracing and observability for OmniTrader."""

from omnitrader.tracing.otel import (
    get_tracer,
    is_tracing_enabled,
    setup_tracing,
    shutdown_tracing,
)
from omnitrader.tracing.spans import (
    trace_agent,
    trace_analysis,
    trace_decision,
    trace_execution,
)

__all__ = [
    "setup_tracing",
    "shutdown_tracing",
    "get_tracer",
    "is_tracing_enabled",
    "trace_analysis",
    "trace_agent",
    "trace_decision",
    "trace_execution",
]
