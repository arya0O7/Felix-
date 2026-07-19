"""
Event envelope schemas — NautilusTrader-inspired durable event contracts.

Every event published on the bus carries this envelope. The schema is
versioned so consumers can handle evolution gracefully.
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, Optional
from uuid import uuid4

from pydantic import BaseModel, Field

from omnitrader.core.types import EventType


class EventEnvelope(BaseModel):
    """
    Durable event envelope — the atomic unit on the event bus.

    Follows the contract from architecture section 17.3:
      event_id · event_type · schema_version · occurred_at · producer
      correlation_id · causation_id · aggregate_id · payload
    """

    event_id: str = Field(default_factory=lambda: uuid4().hex[:12])
    event_type: EventType
    schema_version: int = 1
    occurred_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    producer: str = ""

    correlation_id: str = ""
    causation_id: str = ""  # ID of the event that caused this one
    aggregate_id: str = ""  # Ticker or entity this event relates to

    payload: Dict[str, Any] = Field(default_factory=dict)
    metadata: Dict[str, Any] = Field(default_factory=dict)

    def cause(self, causation_id: str) -> "EventEnvelope":
        """Set the causation chain and return self for chaining."""
        self.causation_id = causation_id
        return self

    def with_correlation(self, correlation_id: str) -> "EventEnvelope":
        """Set correlation ID and return self for chaining."""
        self.correlation_id = correlation_id
        return self
