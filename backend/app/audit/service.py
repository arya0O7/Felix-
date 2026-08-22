"""Audit Service — Facade for Phase 12 Explainability & Audit Engine.

Unifies AuditEngine, AuditRepository, and EventBus.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.audit.engine import AuditEngine
from app.audit.repository import AuditRepository
from app.events.bus import EventBus
from app.shared.contracts.audit import (
    AuditRecord,
    DecisionDiff,
    TimelineEvent,
    TradeStory,
)

logger = logging.getLogger(__name__)


class AuditService:
    """Service facade managing audit records, decision traces, stories, and diffs."""

    def __init__(
        self,
        event_bus: EventBus,
        session: AsyncSession | None = None,
    ) -> None:
        self.event_bus = event_bus
        self.session = session
        self.engine = AuditEngine(event_bus=event_bus)
        self.repository = AuditRepository(session=session)

    def set_session(self, session: AsyncSession) -> None:
        """Inject request-scoped database session."""
        self.session = session
        self.repository.session = session

    async def create_audit_record(
        self,
        decision_id: str,
        symbol: str,
        timeframe: str = "M15",
        direction: str = "Bullish",
        candidate_id: str | None = None,
        stage_data: dict[str, dict[str, Any]] | None = None,
        context_data: dict[str, Any] | None = None,
    ) -> AuditRecord:
        """Generate and persist full AuditRecord."""
        record = self.engine.create_audit_record(
            decision_id=decision_id,
            symbol=symbol,
            timeframe=timeframe,
            direction=direction,
            candidate_id=candidate_id,
            stage_data=stage_data,
            context_data=context_data,
        )
        await self.repository.save_audit_record(record)
        return record

    async def get_audit_by_decision_id(self, decision_id: str) -> AuditRecord | None:
        """Fetch audit record by decision ID."""
        return await self.repository.get_audit_by_decision_id(decision_id)

    async def list_audit_records(self, limit: int = 100) -> list[AuditRecord]:
        """List historical audit records."""
        return await self.repository.list_audit_records(limit=limit)

    async def get_timeline(self, limit: int = 100) -> list[TimelineEvent]:
        """Fetch chronological timeline events."""
        return await self.repository.get_timeline(limit=limit)

    async def get_trade_story(self, decision_id: str) -> TradeStory | None:
        """Fetch human-readable trade story for a decision."""
        rec = await self.get_audit_by_decision_id(decision_id)
        if not rec:
            return None
        return self.engine.story_generator.generate_story(
            decision_id=decision_id,
            symbol=rec.trace.symbol if rec.trace else "EURUSD",
        )

    async def compare_decisions(self, decision_id_a: str, decision_id_b: str) -> DecisionDiff | None:
        """Compare two decision audit records."""
        rec_a = await self.get_audit_by_decision_id(decision_id_a)
        rec_b = await self.get_audit_by_decision_id(decision_id_b)

        if not rec_a or not rec_b:
            return None

        return self.engine.compare_decisions(audit_a=rec_a, audit_b=rec_b)
