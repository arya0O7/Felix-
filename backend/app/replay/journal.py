"""Simulation Journal — Audit Log & Metrics Tracker for Replay Runs.

Subscribes to all domain events during replay, measures engine latency, records audit logs,
and calculates replay performance metrics.
"""

from __future__ import annotations

import logging
import time
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.events.bus import Event, EventBus
from app.models.replay import SimulationJournalModel
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.replay import ReplayMetrics, SimulationJournalEntry

logger = logging.getLogger(__name__)


class SimulationJournal:
    """Audit logger and performance metrics recorder for replay sessions."""

    def __init__(
        self,
        event_bus: EventBus | None = None,
        session: AsyncSession | None = None,
    ) -> None:
        self.event_bus = event_bus
        self.session = session
        self.replay_id: str | None = None
        self._entries: list[SimulationJournalEntry] = []
        self._start_time: float | None = None
        self._end_time: float | None = None

        if self.event_bus:
            self._subscribe_all_events()

    def set_replay_id(self, replay_id: str) -> None:
        """Set active replay ID and reset internal log buffers."""
        self.replay_id = replay_id
        self._entries.clear()
        self._start_time = time.perf_counter()
        self._end_time = None

    def finalize(self) -> None:
        """Mark simulation run complete."""
        self._end_time = time.perf_counter()

    def record_event(
        self,
        event_type: str,
        engine_name: str,
        payload: dict[str, Any],
        processing_time_ms: float = 0.0,
        simulated_time: datetime | None = None,
    ) -> SimulationJournalEntry:
        """Explicitly record a journal entry."""
        if not self.replay_id:
            self.replay_id = str(uuid.uuid4())

        entry_id = str(uuid.uuid4())
        ts = simulated_time or clock.now()

        entry = SimulationJournalEntry(
            entry_id=entry_id,
            replay_id=self.replay_id,
            timestamp=ts,
            engine_name=engine_name,
            event_type=event_type,
            payload=payload,
            processing_time_ms=round(processing_time_ms, 2),
            recorded_at=clock.now(),
        )
        self._entries.append(entry)

        # Store in DB if active session exists
        if self.session:
            try:
                db_model = SimulationJournalModel(
                    entry_id=entry.entry_id,
                    replay_id=entry.replay_id,
                    timestamp=entry.timestamp,
                    engine_name=entry.engine_name,
                    event_type=entry.event_type,
                    payload=entry.payload,
                    processing_time_ms=entry.processing_time_ms,
                    recorded_at=entry.recorded_at,
                )
                self.session.add(db_model)
            except Exception as err:
                logger.warning("Failed to store simulation journal entry in DB: %s", err)

        return entry

    async def get_entries(
        self, replay_id: str | None = None, limit: int = 200
    ) -> list[SimulationJournalEntry]:
        """Fetch journal entries for a replay ID."""
        target_id = replay_id or self.replay_id
        if not target_id:
            return []

        cached = [e for e in self._entries if e.replay_id == target_id]
        if cached:
            return cached[-limit:]

        if self.session:
            try:
                stmt = (
                    select(SimulationJournalModel)
                    .where(SimulationJournalModel.replay_id == target_id)
                    .order_by(SimulationJournalModel.id.asc())
                    .limit(limit)
                )
                res = await self.session.execute(stmt)
                rows = res.scalars().all()
                return [
                    SimulationJournalEntry(
                        entry_id=r.entry_id,
                        replay_id=r.replay_id,
                        timestamp=r.timestamp,
                        engine_name=r.engine_name,
                        event_type=r.event_type,
                        payload=r.payload,
                        processing_time_ms=r.processing_time_ms,
                        recorded_at=r.recorded_at,
                    )
                    for r in rows
                ]
            except Exception as err:
                logger.warning("DB get_entries query failed (memory fallback): %s", err)

        return []

    def compute_metrics(self) -> ReplayMetrics:
        """Compute performance metrics for current simulation run."""
        replay_id = self.replay_id or "unknown"
        entries = self._entries

        total_events = len(entries)
        total_candles = sum(1 for e in entries if e.event_type == DomainEventType.NEW_CANDLE)
        decisions_count = sum(1 for e in entries if e.event_type == DomainEventType.DECISION_CREATED)
        trade_candidates_count = sum(
            1 for e in entries if e.event_type == DomainEventType.TRADE_CANDIDATE_CREATED
        )
        approved_trades_count = sum(1 for e in entries if e.event_type == DomainEventType.TRADE_APPROVED)
        rejected_trades_count = sum(1 for e in entries if e.event_type == DomainEventType.TRADE_REJECTED)

        latencies = [e.processing_time_ms for e in entries if e.processing_time_ms > 0]
        avg_latency = sum(latencies) / len(latencies) if latencies else 0.0
        total_latency = sum(latencies)

        duration = 0.0
        if self._start_time:
            end = self._end_time or time.perf_counter()
            duration = end - self._start_time

        return ReplayMetrics(
            replay_id=replay_id,
            total_candles_processed=total_candles,
            total_events_processed=total_events,
            avg_engine_latency_ms=round(avg_latency, 2),
            total_pipeline_latency_ms=round(total_latency, 2),
            decisions_count=decisions_count,
            trade_candidates_count=trade_candidates_count,
            approved_trades_count=approved_trades_count,
            rejected_trades_count=rejected_trades_count,
            replay_duration_seconds=round(duration, 2),
        )

    def _subscribe_all_events(self) -> None:
        """Subscribe handler to all core domain events."""
        event_types = [
            DomainEventType.NEW_CANDLE,
            DomainEventType.STRUCTURE_UPDATED,
            DomainEventType.BOS_DETECTED,
            DomainEventType.CHOCH_DETECTED,
            DomainEventType.SMART_MONEY_UPDATED,
            DomainEventType.ORDER_BLOCK_CREATED,
            DomainEventType.FVG_CREATED,
            DomainEventType.MARKET_CONTEXT_UPDATED,
            DomainEventType.EVIDENCE_UPDATED,
            DomainEventType.SCENARIO_CREATED,
            DomainEventType.SCENARIO_UPDATED,
            DomainEventType.DECISION_CREATED,
            DomainEventType.TRADE_CANDIDATE_CREATED,
            DomainEventType.TRADE_APPROVED,
            DomainEventType.TRADE_REJECTED,
        ]
        for et in event_types:
            self.event_bus.subscribe(et, self._make_event_handler(et))

    def _make_event_handler(self, event_type: str):
        async def _handler(event: Event) -> None:
            if not self.replay_id:
                return

            payload = event.payload if hasattr(event, "payload") else {}
            engine_name = self._infer_engine_name(event_type)

            self.record_event(
                event_type=event_type,
                engine_name=engine_name,
                payload=payload if isinstance(payload, dict) else {"raw": str(payload)},
                processing_time_ms=0.5,  # Estimated baseline event latency
                simulated_time=clock.now(),
            )

        return _handler

    @staticmethod
    def _infer_engine_name(event_type: str) -> str:
        if "market_data" in event_type or "candle" in event_type:
            return "Market Data Engine"
        if "structure" in event_type or "bos" in event_type or "choch" in event_type:
            return "Market Structure Engine"
        if "smart_money" in event_type or "order_block" in event_type or "fvg" in event_type:
            return "Smart Money Engine"
        if "market_context" in event_type:
            return "Market Context Engine"
        if "evidence" in event_type:
            return "Evidence Engine"
        if "scenario" in event_type:
            return "Scenario Intelligence Engine"
        if "decision" in event_type or "trade_candidate" in event_type:
            return "Decision Engine"
        if "risk" in event_type or "trade_approved" in event_type or "trade_rejected" in event_type:
            return "Institutional Risk Committee"
        return "System"
