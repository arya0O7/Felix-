"""
Pre-defined span helpers for common OmniTrader operations.

Each helper creates a span with context from the operation it wraps.
Designed as context managers so they compose naturally with pipeline code.
"""

from __future__ import annotations

import contextlib
from typing import Any, Dict, Generator, Optional

from omnitrader.tracing.otel import get_tracer


@contextlib.contextmanager
def trace_analysis(
    ticker: str,
    correlation_id: str = "",
) -> Generator[Any, None, None]:
    """Wrap a full analysis pipeline run in a span."""
    tracer = get_tracer()
    with tracer.start_as_current_span(
        f"omnitrader.analysis",
        attributes={
            "ticker": ticker,
            "correlation_id": correlation_id,
        },
    ) as span:
        yield span


@contextlib.contextmanager
def trace_agent(
    agent_name: str,
    ticker: str,
    correlation_id: str = "",
    extra: Optional[Dict[str, Any]] = None,
) -> Generator[Any, None, None]:
    """Wrap a single agent execution in a span."""
    attrs = {
        "agent": agent_name,
        "ticker": ticker,
    }
    if correlation_id:
        attrs["correlation_id"] = correlation_id
    if extra:
        attrs.update(extra)

    tracer = get_tracer()
    with tracer.start_as_current_span(
        f"omnitrader.agent.{agent_name}",
        attributes=attrs,
    ) as span:
        yield span


@contextlib.contextmanager
def trace_decision(
    ticker: str,
    correlation_id: str = "",
) -> Generator[Any, None, None]:
    """Wrap a decision engine call in a span."""
    tracer = get_tracer()
    with tracer.start_as_current_span(
        "omnitrader.decision",
        attributes={"ticker": ticker, "correlation_id": correlation_id},
    ) as span:
        yield span


@contextlib.contextmanager
def trace_execution(
    ticker: str,
    direction: str = "",
    quantity: int = 0,
) -> Generator[Any, None, None]:
    """Wrap an order execution in a span."""
    tracer = get_tracer()
    with tracer.start_as_current_span(
        "omnitrader.execution",
        attributes={
            "ticker": ticker,
            "direction": direction,
            "quantity": quantity,
        },
    ) as span:
        yield span


@contextlib.contextmanager
def trace_policy(
    ticker: str,
    rule_count: int = 0,
) -> Generator[Any, None, None]:
    """Wrap a policy engine evaluation in a span."""
    tracer = get_tracer()
    with tracer.start_as_current_span(
        "omnitrader.policy",
        attributes={"ticker": ticker, "rules": rule_count},
    ) as span:
        yield span


@contextlib.contextmanager
def trace_job(job_name: str) -> Generator[Any, None, None]:
    """Wrap a scheduled job execution in a span."""
    tracer = get_tracer()
    with tracer.start_as_current_span(
        f"omnitrader.job.{job_name}",
        attributes={"job": job_name},
    ) as span:
        yield span
