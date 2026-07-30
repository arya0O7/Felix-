"""Tests for SnapshotSystem."""

from datetime import datetime, timezone
import pytest

from app.replay.snapshots import SnapshotSystem


@pytest.mark.asyncio
async def test_snapshot_create_and_retrieve():
    snapshots = SnapshotSystem()
    ts = datetime(2024, 1, 15, 10, 0, tzinfo=timezone.utc)

    state = {
        "structure": {"trend": "Bullish"},
        "smart_money": {"order_blocks": 2},
    }

    snap = await snapshots.create_snapshot(
        replay_id="rep-99",
        timestamp=ts,
        trigger_reason="decision",
        state_data=state,
    )

    assert snap.snapshot_id is not None
    assert snap.replay_id == "rep-99"
    assert snap.trigger_reason == "decision"
    assert snap.state_data["structure"]["trend"] == "Bullish"

    fetched = await snapshots.get_snapshots("rep-99")
    assert len(fetched) == 1
    assert fetched[0].snapshot_id == snap.snapshot_id
