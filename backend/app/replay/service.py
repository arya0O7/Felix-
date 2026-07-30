"""Replay Service — Facade Layer for Simulation & Replay Platform.

Unifies ReplayController, DatasetManager, SimulationJournal, SnapshotSystem, and ReplayInspector
into a single entry point for API endpoints.
"""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.events.bus import EventBus
from app.replay.controller import ReplayController
from app.replay.dataset import DatasetManager
from app.replay.inspector import ReplayInspector
from app.replay.journal import SimulationJournal
from app.replay.snapshots import SnapshotSystem
from app.shared.contracts.replay import (
    DatasetImportRequest,
    DatasetMetadata,
    ReplayInspectionPoint,
    ReplayMetrics,
    ReplaySnapshot,
    ReplaySpeed,
    ReplayStartRequest,
    ReplayState,
    SimulationJournalEntry,
)

logger = logging.getLogger(__name__)


class ReplayService:
    """Facade service orchestrating all sub-components of the Simulation & Replay Platform."""

    def __init__(
        self,
        event_bus: EventBus,
        session: AsyncSession | None = None,
    ) -> None:
        self.event_bus = event_bus
        self.session = session
        self.dataset_manager = DatasetManager(session)
        self.journal = SimulationJournal(event_bus=event_bus, session=session)
        self.snapshots = SnapshotSystem(session)
        self.inspector = ReplayInspector()

        self.controller = ReplayController(
            event_bus=event_bus,
            dataset_manager=self.dataset_manager,
            journal=self.journal,
            snapshots=self.snapshots,
        )

    def set_session(self, session: AsyncSession) -> None:
        """Inject request-scoped database session."""
        self.session = session
        self.dataset_manager.session = session
        self.journal.session = session
        self.snapshots.session = session

    # --- Replay Playback Controls ---

    async def get_status(self) -> ReplayState:
        """Get current replay status."""
        return self.controller.state

    async def start_replay(self, request: ReplayStartRequest) -> ReplayState:
        """Start a simulation replay run."""
        return await self.controller.start(request)

    async def pause_replay(self) -> ReplayState:
        """Pause playback."""
        return await self.controller.pause()

    async def resume_replay(self) -> ReplayState:
        """Resume playback."""
        return await self.controller.resume()

    async def stop_replay(self) -> ReplayState:
        """Stop playback."""
        return await self.controller.stop()

    async def seek_replay(self, target_timestamp: datetime) -> ReplayState:
        """Seek to specific timestamp."""
        return await self.controller.seek(target_timestamp)

    async def set_speed(self, speed: ReplaySpeed) -> ReplayState:
        """Update playback speed multiplier."""
        return await self.controller.set_speed(speed)

    async def step_replay(self) -> ReplayState:
        """Step one candle forward."""
        return await self.controller.step()

    # --- Dataset Management ---

    async def import_dataset(self, request: DatasetImportRequest) -> DatasetMetadata:
        """Import historical dataset from CSV or candle dictionary list."""
        return await self.dataset_manager.import_dataset(request)

    async def list_datasets(self) -> list[DatasetMetadata]:
        """Get all imported datasets."""
        return await self.dataset_manager.list_datasets()

    async def get_dataset(self, dataset_id: str) -> DatasetMetadata | None:
        """Get dataset metadata by ID."""
        return await self.dataset_manager.get_dataset(dataset_id)

    # --- Journal & Metrics ---

    async def get_journal_entries(
        self, replay_id: str | None = None, limit: int = 200
    ) -> list[SimulationJournalEntry]:
        """Fetch audit log entries for a simulation run."""
        return await self.journal.get_entries(replay_id, limit)

    def get_metrics(self) -> ReplayMetrics:
        """Get aggregated metrics for the active simulation run."""
        return self.journal.compute_metrics()

    # --- Snapshots ---

    async def create_snapshot(
        self, trigger_reason: str = "manual", state_data: dict[str, Any] | None = None
    ) -> ReplaySnapshot:
        """Create a state snapshot at the current replay point."""
        state = self.controller.state
        if not state.current_timestamp:
            raise ValueError("Cannot create snapshot when replay is not active or timestamp is missing.")

        return await self.snapshots.create_snapshot(
            replay_id=state.replay_id,
            timestamp=state.current_timestamp,
            trigger_reason=trigger_reason,
            state_data=state_data or {},
        )

    async def list_snapshots(self, replay_id: str | None = None) -> list[ReplaySnapshot]:
        """List snapshots for a replay session."""
        target_id = replay_id or self.controller.state.replay_id
        return await self.snapshots.get_snapshots(target_id)

    # --- Inspector ---

    async def inspect_current(
        self,
        market_structure: dict[str, Any] | None = None,
        smart_money: dict[str, Any] | None = None,
        market_context: dict[str, Any] | None = None,
        evidence: dict[str, Any] | None = None,
        scenarios: list[dict[str, Any]] | None = None,
        decision: dict[str, Any] | None = None,
        risk_approval: dict[str, Any] | None = None,
    ) -> ReplayInspectionPoint:
        """Inspect detailed state at the current replay point."""
        state = self.controller.state
        ts = state.current_timestamp or datetime.now()
        entries = await self.journal.get_entries(state.replay_id, limit=50)

        return self.inspector.inspect_point(
            replay_id=state.replay_id,
            timestamp=ts,
            market_structure=market_structure,
            smart_money=smart_money,
            market_context=market_context,
            evidence=evidence,
            scenarios=scenarios,
            decision=decision,
            risk_approval=risk_approval,
            journal_entries=entries,
        )
