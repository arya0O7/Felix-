"""Tests for ReplayController."""

import pytest

from app.events.bus import EventBus
from app.replay.controller import ReplayController
from app.replay.dataset import DatasetManager
from app.replay.journal import SimulationJournal
from app.replay.snapshots import SnapshotSystem
from app.shared.contracts.replay import (
    DatasetImportRequest,
    ReplayMode,
    ReplaySpeed,
    ReplayStartRequest,
    ReplayStatus,
)

SAMPLE_CSV = """timestamp,open,high,low,close,volume
2024-01-15T10:00:00Z,1.1000,1.1020,1.0980,1.1010,1000
2024-01-15T10:15:00Z,1.1010,1.1030,1.1000,1.1025,1200
2024-01-15T10:30:00Z,1.1025,1.1050,1.1020,1.1040,1500
"""


@pytest.mark.asyncio
async def test_replay_controller_lifecycle():
    bus = EventBus()
    dataset_mgr = DatasetManager()
    journal = SimulationJournal(event_bus=bus)
    snapshots = SnapshotSystem()

    # Import dataset
    ds = await dataset_mgr.import_dataset(
        DatasetImportRequest(
            name="Test dataset",
            symbol="EURUSD",
            timeframe="M15",
            csv_content=SAMPLE_CSV,
        )
    )

    controller = ReplayController(
        event_bus=bus,
        dataset_manager=dataset_mgr,
        journal=journal,
        snapshots=snapshots,
    )

    # 1. Start replay in FULL mode
    start_req = ReplayStartRequest(
        dataset_id=ds.dataset_id,
        mode=ReplayMode.FULL,
        speed=ReplaySpeed.SPEED_100X,
    )
    state = await controller.start(start_req)
    assert state.status == ReplayStatus.PLAYING
    assert state.total_candles == 3

    # Pause
    state = await controller.pause()
    assert state.status == ReplayStatus.PAUSED

    # Step
    state = await controller.step()
    assert state.processed_candles == 1

    # Stop
    state = await controller.stop()
    assert state.status == ReplayStatus.STOPPED
