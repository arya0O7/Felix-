"""Tests for DatasetManager."""

import pytest

from app.replay.dataset import DatasetManager
from app.shared.contracts.replay import DatasetImportRequest


SAMPLE_CSV = """timestamp,open,high,low,close,volume
2024-01-15T10:00:00Z,1.1000,1.1020,1.0980,1.1010,1000
2024-01-15T10:15:00Z,1.1010,1.1030,1.1000,1.1025,1200
2024-01-15T10:30:00Z,1.1025,1.1050,1.1020,1.1040,1500
"""


@pytest.mark.asyncio
async def test_dataset_import_csv():
    manager = DatasetManager()
    request = DatasetImportRequest(
        name="EURUSD M15 Test",
        symbol="EURUSD",
        timeframe="M15",
        source="CSV",
        csv_content=SAMPLE_CSV,
    )

    metadata = await manager.import_dataset(request)
    assert metadata.symbol == "EURUSD"
    assert metadata.timeframe == "M15"
    assert metadata.total_candles == 3
    assert metadata.quality_score == 100.0

    candles = await manager.get_dataset_candles(metadata.dataset_id)
    assert len(candles) == 3
    assert candles[0].open == 1.1000
    assert candles[2].close == 1.1040


@pytest.mark.asyncio
async def test_list_datasets():
    manager = DatasetManager()
    request = DatasetImportRequest(
        name="GBPUSD H1 Test",
        symbol="GBPUSD",
        timeframe="H1",
        source="CSV",
        csv_content=SAMPLE_CSV,
    )
    await manager.import_dataset(request)

    datasets = await manager.list_datasets()
    assert len(datasets) == 1
    assert datasets[0].symbol == "GBPUSD"
