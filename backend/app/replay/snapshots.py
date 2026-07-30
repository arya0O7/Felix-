"""Snapshot System for Replay Checkpointing and State Restoration.

Captures, persists, and restores full system state across all engines at specific replay checkpoints.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.models.replay import ReplaySnapshotModel
from app.shared.contracts.replay import ReplaySnapshot

logger = logging.getLogger(__name__)


class SnapshotSystem:
    """Manages creation, retrieval, and restoration of simulation state snapshots."""

    def __init__(self, session: AsyncSession | None = None) -> None:
        self.session = session
        self._memory_snapshots: dict[str, ReplaySnapshot] = {}

    async def create_snapshot(
        self,
        replay_id: str,
        timestamp: datetime,
        trigger_reason: str,
        state_data: dict[str, Any],
    ) -> ReplaySnapshot:
        """Create and persist a state snapshot."""
        snapshot_id = str(uuid.uuid4())
        created_at = clock.now()

        snapshot = ReplaySnapshot(
            snapshot_id=snapshot_id,
            replay_id=replay_id,
            timestamp=timestamp,
            trigger_reason=trigger_reason,
            state_data=state_data,
            created_at=created_at,
        )

        self._memory_snapshots[snapshot_id] = snapshot

        if self.session:
            try:
                db_model = ReplaySnapshotModel(
                    snapshot_id=snapshot_id,
                    replay_id=replay_id,
                    timestamp=timestamp,
                    trigger_reason=trigger_reason,
                    state_data=state_data,
                    created_at=created_at,
                )
                self.session.add(db_model)
                await self.session.flush()
            except Exception as err:
                logger.warning("Failed to store snapshot in DB: %s", err)

        logger.info(
            "Created snapshot %s for replay %s at %s (reason: %s)",
            snapshot_id,
            replay_id,
            timestamp.isoformat(),
            trigger_reason,
        )

        return snapshot

    async def get_snapshots(self, replay_id: str) -> list[ReplaySnapshot]:
        """Get all snapshots for a given replay session."""
        cached = [s for s in self._memory_snapshots.values() if s.replay_id == replay_id]
        if cached:
            return sorted(cached, key=lambda s: s.timestamp)

        if self.session:
            try:
                stmt = (
                    select(ReplaySnapshotModel)
                    .where(ReplaySnapshotModel.replay_id == replay_id)
                    .order_by(ReplaySnapshotModel.timestamp.asc())
                )
                res = await self.session.execute(stmt)
                rows = res.scalars().all()
                return [
                    ReplaySnapshot(
                        snapshot_id=r.snapshot_id,
                        replay_id=r.replay_id,
                        timestamp=r.timestamp,
                        trigger_reason=r.trigger_reason,
                        state_data=r.state_data,
                        created_at=r.created_at,
                    )
                    for r in rows
                ]
            except Exception as err:
                logger.warning("DB get_snapshots query failed (memory fallback): %s", err)

        return []

    async def get_snapshot(self, snapshot_id: str) -> ReplaySnapshot | None:
        """Get a single snapshot by ID."""
        if snapshot_id in self._memory_snapshots:
            return self._memory_snapshots[snapshot_id]

        if self.session:
            try:
                stmt = select(ReplaySnapshotModel).where(ReplaySnapshotModel.snapshot_id == snapshot_id)
                res = await self.session.execute(stmt)
                r = res.scalar_one_or_none()
                if r:
                    return ReplaySnapshot(
                        snapshot_id=r.snapshot_id,
                        replay_id=r.replay_id,
                        timestamp=r.timestamp,
                        trigger_reason=r.trigger_reason,
                        state_data=r.state_data,
                        created_at=r.created_at,
                    )
            except Exception as err:
                logger.warning("DB get_snapshot query failed (memory fallback): %s", err)
        return None
