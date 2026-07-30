"""AI Observability — latency, cost, tokens, tool calls, quality tracking."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)


@dataclass
class AIUsage:
    """Tracks usage for a single AI call."""
    conversation_id: str = ""
    tool_name: str = ""
    model: str = ""
    provider: str = ""
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    tool_calls: int = 0
    retrieval_sources: list[str] = field(default_factory=list)
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class AIMetrics:
    """Aggregated AI metrics."""
    total_requests: int = 0
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_cost_usd: float = 0.0
    avg_latency_ms: float = 0.0
    tool_call_count: int = 0
    cache_hit_rate: float = 0.0
    provider_usage: dict[str, int] = field(default_factory=dict)
    model_usage: dict[str, int] = field(default_factory=dict)


class AIObserver:
    """Tracks all AI operations for observability.

    Records latency, cost, tokens, tool calls, cache hits,
    and retrieval quality metrics.
    """

    def __init__(self) -> None:
        self._calls: list[AIUsage] = []
        self._start_time = time.monotonic()

    def record(self, usage: AIUsage) -> None:
        self._calls.append(usage)

    def record_call(self, **kwargs: Any) -> None:
        self.record(AIUsage(**kwargs))

    def start_timer(self) -> float:
        return time.monotonic()

    def elapsed_ms(self, start: float) -> float:
        return (time.monotonic() - start) * 1000

    def get_metrics(self) -> AIMetrics:
        if not self._calls:
            return AIMetrics()

        total_latency = sum(c.latency_ms for c in self._calls)
        provider_counts: dict[str, int] = {}
        model_counts: dict[str, int] = {}
        for c in self._calls:
            provider_counts[c.provider] = provider_counts.get(c.provider, 0) + 1
            model_counts[c.model] = model_counts.get(c.model, 0) + 1

        return AIMetrics(
            total_requests=len(self._calls),
            total_input_tokens=sum(c.input_tokens for c in self._calls),
            total_output_tokens=sum(c.output_tokens for c in self._calls),
            total_cost_usd=sum(c.cost_usd for c in self._calls),
            avg_latency_ms=total_latency / len(self._calls),
            tool_call_count=sum(c.tool_calls for c in self._calls),
            provider_usage=provider_counts,
            model_usage=model_counts,
        )

    def get_recent(self, limit: int = 50) -> list[AIUsage]:
        return self._calls[-limit:]


_observer: AIObserver | None = None


def get_ai_observer() -> AIObserver:
    global _observer
    if _observer is None:
        _observer = AIObserver()
    return _observer
