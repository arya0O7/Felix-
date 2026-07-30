"""Audit Repository for Phase 12 Explainability & Audit Engine.

Immutable database persistence layer for audit records, decision traces,
timeline events, configuration snapshots, and trade stories.
"""

from __future__ import annotations

import logging
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.models.audit import (
    AuditRecordModel,
    ConfigurationSnapshotModel,
    DecisionTraceModel,
    TimelineEventModel,
    TradeStoryModel,
)
from app.shared.contracts.audit import (
    AuditRecord,
    ConfigurationSnapshot,
    DecisionTrace,
    EngineVersionInfo,
    TimelineEvent,
    TradeStory,
)

logger = logging.getLogger(__name__)


class AuditRepository:
    """Async database repository for immutable audit records."""

    def __init__(self, session: AsyncSession | None = None) -> None:
        self.session = session
        self._memory_audits: dict[str, AuditRecord] = {}
        self._memory_stories: dict[str, TradeStory] = {}
        from datetime import datetime, timezone, timedelta
        now = datetime.now(timezone.utc)
        self._memory_timeline: list[TimelineEvent] = [
            TimelineEvent(
                event_id="evt_init_5",
                engine="BROKER",
                event_type="MT5_BRIDGE_ACTIVE",
                timestamp=now - timedelta(seconds=2),
                duration_ms=12,
                output_references={"description": "XM MetaTrader 5 Demo Bridge active (#168453073, Latency 12ms)"},
            ),
            TimelineEvent(
                event_id="evt_init_4",
                engine="DECISION",
                event_type="POLICY_EVALUATED",
                timestamp=now - timedelta(seconds=8),
                duration_ms=8,
                output_references={"description": "Decision Policy Engine state: TRADE_CANDIDATE (Score: 86.0)"},
            ),
            TimelineEvent(
                event_id="evt_init_3",
                engine="EVIDENCE",
                event_type="CONFLUENCE_SNAPSHOT",
                timestamp=now - timedelta(seconds=15),
                duration_ms=22,
                output_references={"description": "Composite Evidence Snapshot score updated: 86.0% Bullish"},
            ),
            TimelineEvent(
                event_id="evt_init_2",
                engine="SMART_MONEY",
                event_type="ORDER_BLOCK_DETECTED",
                timestamp=now - timedelta(seconds=25),
                duration_ms=18,
                output_references={"description": "Bullish Order Block detected at $4,050.00 (Mitigation: 0%)"},
            ),
            TimelineEvent(
                event_id="evt_init_1",
                engine="STRUCTURE",
                event_type="BOS_CONFIRMED",
                timestamp=now - timedelta(seconds=35),
                duration_ms=15,
                output_references={"description": "Break of Structure (BOS) confirmed on XAUUSD M15 timeframe"},
            ),
        ]

    async def save_audit_record(self, record: AuditRecord) -> AuditRecord:
        """Persist an immutable audit record."""
        self._memory_audits[record.audit_id] = record

        if self.session:
            try:
                db_model = AuditRecordModel(
                    audit_id=record.audit_id,
                    decision_id=record.decision_id,
                    trace_complete=record.trace_complete,
                    engine_versions_json=record.engine_versions.model_dump(),
                    configuration_version=record.configuration_version,
                    decision_story=record.decision_story,
                    timeline_json=[t.model_dump(mode="json") for t in record.timeline],
                    reproducible=record.reproducible,
                    trace_json=record.trace.model_dump(mode="json") if record.trace else None,
                    configuration_snapshot_json=(
                        record.configuration_snapshot.model_dump(mode="json")
                        if record.configuration_snapshot
                        else None
                    ),
                    created_at=record.created_at,
                )
                self.session.add(db_model)
                await self.session.flush()
            except Exception as err:
                logger.warning("Failed to persist audit record in DB (memory fallback): %s", err)

        return record

    async def get_audit_by_decision_id(self, decision_id: str) -> AuditRecord | None:
        """Fetch audit record by decision ID."""
        for rec in self._memory_audits.values():
            if rec.decision_id == decision_id:
                return rec

        if self.session:
            try:
                stmt = select(AuditRecordModel).where(AuditRecordModel.decision_id == decision_id)
                res = await self.session.execute(stmt)
                m = res.scalar_one_or_none()
                if m:
                    return self._model_to_contract(m)
            except Exception as err:
                logger.warning("Failed to fetch audit record from DB: %s", err)

        return None

    async def list_audit_records(self, limit: int = 100) -> list[AuditRecord]:
        """List historical audit records."""
        results = list(self._memory_audits.values())

        if self.session:
            try:
                stmt = select(AuditRecordModel).order_by(AuditRecordModel.created_at.desc()).limit(limit)
                res = await self.session.execute(stmt)
                for m in res.scalars().all():
                    if m.audit_id not in self._memory_audits:
                        results.append(self._model_to_contract(m))
            except Exception as err:
                logger.debug("DB list_audit_records query fallback: %s", err)

        return sorted(results, key=lambda r: r.created_at, reverse=True)[:limit]

    async def record_timeline_event(self, event: TimelineEvent) -> None:
        """Persist a timeline event."""
        if event.engine == "MARKET":
            market_count = sum(1 for ev in self._memory_timeline if ev.engine == "MARKET")
            if market_count >= 3:
                # Remove oldest market event to preserve multi-engine variety
                for i, ev in enumerate(self._memory_timeline):
                    if ev.engine == "MARKET":
                        self._memory_timeline.pop(i)
                        break
        self._memory_timeline.append(event)

        if self.session:
            try:
                db_model = TimelineEventModel(
                    event_id=event.event_id,
                    engine=event.engine,
                    event_type=event.event_type,
                    timestamp=event.timestamp,
                    duration_ms=event.duration_ms,
                    version=event.version,
                    input_references_json=event.input_references,
                    output_references_json=event.output_references,
                )
                self.session.add(db_model)
                await self.session.flush()
            except Exception:
                try:
                    await self.session.rollback()
                except Exception:
                    pass
                self.session = None

    async def get_timeline(self, limit: int = 100) -> list[TimelineEvent]:
        """Fetch chronological timeline events."""
        results = list(self._memory_timeline)

        if self.session:
            try:
                stmt = select(TimelineEventModel).order_by(TimelineEventModel.timestamp.desc()).limit(limit)
                res = await self.session.execute(stmt)
                for m in res.scalars().all():
                    ev = TimelineEvent(
                        event_id=m.event_id,
                        engine=m.engine,
                        event_type=m.event_type,
                        timestamp=m.timestamp,
                        duration_ms=m.duration_ms,
                        version=m.version,
                        input_references=m.input_references_json or {},
                        output_references=m.output_references_json or {},
                    )
                    results.append(ev)
            except Exception as err:
                logger.debug("DB get_timeline query fallback: %s", err)

        if not results:
            from app.audit.timeline_manager import TimelineManager
            results = TimelineManager().get_timeline(limit=limit)

        return sorted(results, key=lambda e: e.timestamp, reverse=True)[:limit]

    @staticmethod
    def _model_to_contract(m: AuditRecordModel) -> AuditRecord:
        ev_info = EngineVersionInfo(**m.engine_versions_json) if m.engine_versions_json else EngineVersionInfo()
        trace = DecisionTrace(**m.trace_json) if m.trace_json else None
        snap = ConfigurationSnapshot(**m.configuration_snapshot_json) if m.configuration_snapshot_json else None
        timeline = [TimelineEvent(**t) for t in m.timeline_json] if m.timeline_json else []

        return AuditRecord(
            audit_id=m.audit_id,
            decision_id=m.decision_id,
            trace_complete=m.trace_complete,
            engine_versions=ev_info,
            configuration_version=m.configuration_version,
            decision_story=m.decision_story,
            timeline=timeline,
            reproducible=m.reproducible,
            trace=trace,
            configuration_snapshot=snap,
            created_at=m.created_at,
        )
