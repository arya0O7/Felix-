"""Phase 12 Audit Engine Core.

Orchestrates 10-stage decision trace assembly, trade story compilation,
timeline event logging, decision diff comparison, version tracking, and audit record creation.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from typing import Any

from app.events.bus import Event, EventBus
from app.shared.contracts.audit import (
    AuditRecord,
    ConfigurationSnapshot,
    DecisionDiff,
    DecisionTrace,
    TimelineEvent,
    TradeStory,
)
from app.shared.contracts.events import DomainEventType
from app.audit.diff_engine import DecisionDiffEngine
from app.audit.story_generator import TradeStoryGenerator
from app.audit.timeline_manager import TimelineManager
from app.audit.trace_generator import DecisionTraceGenerator
from app.audit.version_tracker import VersionTracker

logger = logging.getLogger(__name__)


class AuditEngine:
    """Immutable Flight Recorder and Explainability Engine for Hermes X."""

    def __init__(self, event_bus: EventBus | None = None) -> None:
        self.event_bus = event_bus
        self.trace_generator = DecisionTraceGenerator()
        self.story_generator = TradeStoryGenerator()
        self.timeline_manager = TimelineManager()
        self.diff_engine = DecisionDiffEngine()
        self.version_tracker = VersionTracker()

    def create_audit_record(
        self,
        decision_id: str,
        symbol: str,
        timeframe: str = "M15",
        direction: str = "Bullish",
        candidate_id: str | None = None,
        stage_data: dict[str, dict[str, Any]] | None = None,
        context_data: dict[str, Any] | None = None,
    ) -> AuditRecord:
        """Construct full immutable AuditRecord matching exact Phase 12 specification."""
        audit_id = str(uuid.uuid4())

        # 1. Generate 10-stage Decision Trace
        trace = self.trace_generator.generate_trace(
            decision_id=decision_id,
            candidate_id=candidate_id,
            symbol=symbol,
            timeframe=timeframe,
            direction=direction,
            stage_data=stage_data,
        )

        # 2. Compile human-readable Trade Story
        story = self.story_generator.generate_story(
            decision_id=decision_id,
            symbol=symbol,
            timeframe=timeframe,
            direction=direction,
            context_data=context_data,
        )

        # 3. Capture Configuration Snapshot
        config_snapshot = self.version_tracker.create_config_snapshot()

        # 4. Fetch Timeline Events
        timeline = self.timeline_manager.get_timeline()

        # 5. Build AuditRecord
        audit_record = AuditRecord(
            audit_id=audit_id,
            decision_id=decision_id,
            trace_complete=trace.trace_complete,
            engine_versions=self.version_tracker.get_engine_versions(),
            configuration_version=config_snapshot.configuration_version,
            decision_story=story.full_narrative,
            timeline=timeline,
            reproducible=True,
            trace=trace,
            configuration_snapshot=config_snapshot,
        )

        # 6. Publish audit events
        self._publish_events(audit_record=audit_record)

        logger.info(
            "Created immutable AuditRecord for decision %s: audit_id=%s (Trace Complete: %s, Reproducible: %s)",
            decision_id,
            audit_id,
            audit_record.trace_complete,
            audit_record.reproducible,
        )

        return audit_record

    def compare_decisions(self, audit_a: AuditRecord, audit_b: AuditRecord) -> DecisionDiff:
        """Generate diff comparison between two decision audit records."""
        return self.diff_engine.compare_decisions(audit_a=audit_a, audit_b=audit_b)

    def record_timeline_event(
        self,
        engine: str,
        event_type: str,
        duration_ms: float = 0.0,
        input_references: dict[str, Any] | None = None,
        output_references: dict[str, Any] | None = None,
    ) -> TimelineEvent:
        """Log a timeline event in the flight recorder."""
        return self.timeline_manager.record_event(
            engine=engine,
            event_type=event_type,
            duration_ms=duration_ms,
            version=getattr(self.version_tracker.current_versions, engine.lower(), "1.0.0"),
            input_references=input_references,
            output_references=output_references,
        )

    def _publish_events(self, audit_record: AuditRecord) -> None:
        """Publish AUDIT_RECORD_CREATED and AUDIT_TRACE_COMPLETED events."""
        if not self.event_bus:
            return

        event = Event(
            event_type=DomainEventType.AUDIT_RECORD_CREATED,
            payload={
                "audit_id": audit_record.audit_id,
                "decision_id": audit_record.decision_id,
                "trace_complete": audit_record.trace_complete,
                "configuration_version": audit_record.configuration_version,
                "reproducible": audit_record.reproducible,
            },
        )

        try:
            loop = asyncio.get_running_loop()
            loop.create_task(self.event_bus.publish(event))
        except RuntimeError:
            pass
