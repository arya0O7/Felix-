"""
OpenTelemetry tracing setup.

Provides a no-op fallback when the opentelemetry packages are not
installed, so tracing is always safe to import.

Span names follow convention: omnitrader.<component>.<operation>
"""

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

log = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Try to load OpenTelemetry; fall back to no-op
# ---------------------------------------------------------------------------

_HAS_OTEL = False
try:
    from opentelemetry import trace
    from opentelemetry.sdk.trace import TracerProvider
    from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter
    from opentelemetry.sdk.resources import Resource, SERVICE_NAME
    from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

    _HAS_OTEL = True
except ImportError:
    # No-op fallback
    import contextlib
    from unittest.mock import MagicMock

    trace = MagicMock()  # type: ignore[assignment]


_tracer: Any = None
_is_enabled: bool = False


def setup_tracing(
    service_name: str = "omnitrader",
    otel_endpoint: Optional[str] = None,
    console_export: bool = True,
) -> bool:
    """
    Initialize OpenTelemetry tracing.

    Falls back to no-op if OTEL packages not installed.

    Args:
        service_name: Service name for the resource.
        otel_endpoint: OTLP HTTP endpoint (e.g. http://localhost:4318/v1/traces).
        console_export: Also export spans to console (dev mode).

    Returns:
        True if tracing is active, False if no-op.
    """
    global _tracer, _is_enabled

    if not _HAS_OTEL:
        log.info("OpenTelemetry not installed — tracing is no-op")
        _is_enabled = False
        _tracer = None
        return False

    try:
        resource = Resource.create({SERVICE_NAME: service_name})
        provider = TracerProvider(resource=resource)

        if console_export:
            provider.add_span_processor(
                BatchSpanProcessor(ConsoleSpanExporter())
            )

        if otel_endpoint:
            from opentelemetry.exporter.otlp.proto.http.trace_exporter import (
                OTLPSpanExporter,
            )
            provider.add_span_processor(
                BatchSpanProcessor(OTLPSpanExporter(endpoint=otel_endpoint))
            )

        trace.set_tracer_provider(provider)
        _tracer = trace.get_tracer(service_name)
        _is_enabled = True
        log.info(f"Tracing enabled (console={console_export}, otlp={bool(otel_endpoint)})")
        return True

    except Exception as exc:
        log.warning(f"Failed to initialize tracing: {exc}")
        _is_enabled = False
        _tracer = None
        return False


def get_tracer() -> Any:
    """
    Get the tracer. Returns a no-op tracer if tracing is not set up.
    """
    if _tracer is not None:
        return _tracer
    if _HAS_OTEL:
        from opentelemetry import trace
        return trace.get_tracer(__name__)
    # Absolute fallback
    return _NoopTracer()


def is_tracing_enabled() -> bool:
    return _is_enabled


def shutdown_tracing() -> None:
    """Flush and shutdown the tracer provider."""
    if _is_enabled and _HAS_OTEL:
        from opentelemetry import trace
        provider = trace.get_tracer_provider()
        if hasattr(provider, "shutdown"):
            provider.shutdown()


# ---------------------------------------------------------------------------
# No-op tracer when OTEL not available
# ---------------------------------------------------------------------------

class _NoopSpan:
    """Context manager that does nothing."""
    def __enter__(self):
        return self
    def __exit__(self, *args):
        pass

    def set_attribute(self, key, value):
        pass
    def set_attributes(self, attributes):
        pass
    def add_event(self, name, attributes=None):
        pass
    def record_exception(self, exception):
        pass
    def end(self):
        pass


class _NoopTracer:
    """Dummy tracer for when OTEL isn't installed."""

    def start_as_current_span(self, name, **kwargs):
        return _NoopSpan()

    def start_span(self, name, **kwargs):
        return _NoopSpan()

    @property
    def instrumentation_scope(self):
        return None
