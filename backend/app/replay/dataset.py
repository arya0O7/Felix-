"""Dataset Manager for Historical Simulation Datasets.

Manages CSV / MT5 data import, normalization, quality scoring, and database storage.
"""

from __future__ import annotations

import csv
import io
import logging
import uuid
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core import clock
from app.models.replay import DatasetCandleModel, DatasetModel
from app.shared.contracts.candle import Candle
from app.shared.contracts.replay import DatasetImportRequest, DatasetMetadata

logger = logging.getLogger(__name__)


class DatasetManager:
    """Manages historical simulation dataset lifecycle and storage."""

    def __init__(self, session: AsyncSession | None = None) -> None:
        self.session = session
        self._memory_datasets: dict[str, DatasetMetadata] = {}
        self._memory_candles: dict[str, list[Candle]] = {}

    async def import_dataset(self, request: DatasetImportRequest) -> DatasetMetadata:
        """Parse, validate, and store a historical dataset from CSV or candle dictionary list."""
        dataset_id = str(uuid.uuid4())
        raw_candles: list[dict] = []

        if request.csv_content:
            raw_candles = self._parse_csv(request.csv_content)
        elif request.candles:
            raw_candles = request.candles
        else:
            raise ValueError("Dataset import request must provide csv_content or candles list.")

        if not raw_candles:
            raise ValueError("No valid candle records found in import payload.")

        # Normalize and validate candles
        normalized_candles: list[Candle] = []
        for raw in raw_candles:
            try:
                ts = raw["timestamp"]
                if isinstance(ts, str):
                    # Try parsing standard ISO formats
                    ts = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                if ts.tzinfo is None:
                    ts = ts.replace(tzinfo=timezone.utc)

                c = Candle(
                    symbol=request.symbol,
                    timeframe=request.timeframe,
                    timestamp=ts,
                    open=float(raw["open"]),
                    high=float(raw["high"]),
                    low=float(raw["low"]),
                    close=float(raw["close"]),
                    volume=float(raw.get("volume", 0.0)),
                    provider="replay",
                )
                if c.high >= c.low and c.open > 0 and c.close > 0:
                    normalized_candles.append(c)
            except (KeyError, ValueError, TypeError) as err:
                logger.warning("Skipping invalid candle record in import: %s (error: %s)", raw, err)

        if not normalized_candles:
            raise ValueError("No valid candles remaining after validation.")

        # Sort candles chronologically
        normalized_candles.sort(key=lambda x: x.timestamp)

        start_time = normalized_candles[0].timestamp
        end_time = normalized_candles[-1].timestamp
        total_candles = len(normalized_candles)

        # Compute data quality score
        quality_score = self._compute_quality_score(normalized_candles, request.timeframe)

        metadata = DatasetMetadata(
            dataset_id=dataset_id,
            name=request.name,
            symbol=request.symbol,
            timeframe=request.timeframe,
            source=request.source,
            start_time=start_time,
            end_time=end_time,
            total_candles=total_candles,
            quality_score=round(quality_score, 2),
            created_at=clock.now(),
        )

        # Store in DB if session is available
        if self.session:
            try:
                db_dataset = DatasetModel(
                    dataset_id=dataset_id,
                    name=request.name,
                    symbol=request.symbol,
                    timeframe=request.timeframe,
                    source=request.source,
                    start_time=start_time,
                    end_time=end_time,
                    total_candles=total_candles,
                    quality_score=quality_score,
                    created_at=metadata.created_at,
                )
                self.session.add(db_dataset)

                db_candles = [
                    DatasetCandleModel(
                        dataset_id=dataset_id,
                        symbol=c.symbol,
                        timeframe=c.timeframe,
                        timestamp=c.timestamp,
                        open=c.open,
                        high=c.high,
                        low=c.low,
                        close=c.close,
                        volume=c.volume,
                    )
                    for c in normalized_candles
                ]
                self.session.add_all(db_candles)
                await self.session.flush()
            except Exception as err:
                logger.warning("Failed to store dataset in DB (using memory fallback): %s", err)

        # Cache in memory
        self._memory_datasets[dataset_id] = metadata
        self._memory_candles[dataset_id] = normalized_candles

        logger.info(
            "Imported dataset '%s' (%s) with %d candles (quality: %.1f%%)",
            request.name,
            dataset_id,
            total_candles,
            quality_score,
        )

        return metadata

    async def get_dataset(self, dataset_id: str) -> DatasetMetadata | None:
        """Fetch metadata for a dataset by ID."""
        if dataset_id in self._memory_datasets:
            return self._memory_datasets[dataset_id]

        if self.session:
            try:
                stmt = select(DatasetModel).where(DatasetModel.dataset_id == dataset_id)
                res = await self.session.execute(stmt)
                model = res.scalar_one_or_none()
                if model:
                    return DatasetMetadata(
                        dataset_id=model.dataset_id,
                        name=model.name,
                        symbol=model.symbol,
                        timeframe=model.timeframe,
                        source=model.source,
                        start_time=model.start_time,
                        end_time=model.end_time,
                        total_candles=model.total_candles,
                        quality_score=model.quality_score,
                        created_at=model.created_at,
                    )
            except Exception as err:
                logger.warning("DB get_dataset query failed (memory fallback): %s", err)
        return None

    async def list_datasets(self) -> list[DatasetMetadata]:
        """List all available datasets."""
        results: list[DatasetMetadata] = list(self._memory_datasets.values())

        if self.session:
            try:
                stmt = select(DatasetModel).order_by(DatasetModel.created_at.desc())
                res = await self.session.execute(stmt)
                for model in res.scalars().all():
                    if model.dataset_id not in self._memory_datasets:
                        results.append(
                            DatasetMetadata(
                                dataset_id=model.dataset_id,
                                name=model.name,
                                symbol=model.symbol,
                                timeframe=model.timeframe,
                                source=model.source,
                                start_time=model.start_time,
                                end_time=model.end_time,
                                total_candles=model.total_candles,
                                quality_score=model.quality_score,
                                created_at=model.created_at,
                            )
                        )
            except Exception as err:
                logger.warning("DB list_datasets query failed (memory fallback): %s", err)
        return results

    async def get_dataset_candles(self, dataset_id: str) -> list[Candle]:
        """Fetch all candles belonging to a dataset ordered chronologically."""
        if dataset_id in self._memory_candles:
            return self._memory_candles[dataset_id]

        if self.session:
            try:
                stmt = (
                    select(DatasetCandleModel)
                    .where(DatasetCandleModel.dataset_id == dataset_id)
                    .order_by(DatasetCandleModel.timestamp.asc())
                )
                res = await self.session.execute(stmt)
                rows = res.scalars().all()
                candles = [
                    Candle(
                        symbol=r.symbol,
                        timeframe=r.timeframe,
                        timestamp=r.timestamp,
                        open=r.open,
                        high=r.high,
                        low=r.low,
                        close=r.close,
                        volume=r.volume,
                        provider="replay",
                    )
                    for r in rows
                ]
                self._memory_candles[dataset_id] = candles
                return candles
            except Exception as err:
                logger.warning("DB get_dataset_candles query failed (memory fallback): %s", err)

        return []

    @staticmethod
    def _parse_csv(csv_content: str) -> list[dict]:
        """Parse raw CSV text string into a list of candle dictionary records."""
        f = io.StringIO(csv_content.strip())
        reader = csv.DictReader(f)
        records = []
        for row in reader:
            # Handle common CSV field variations
            timestamp_val = (
                row.get("timestamp")
                or row.get("Timestamp")
                or row.get("datetime")
                or row.get("Date")
            )
            if not timestamp_val:
                continue

            open_val = row.get("open") or row.get("Open")
            high_val = row.get("high") or row.get("High")
            low_val = row.get("low") or row.get("Low")
            close_val = row.get("close") or row.get("Close")
            vol_val = row.get("volume") or row.get("Volume") or 0.0

            if open_val and high_val and low_val and close_val:
                records.append({
                    "timestamp": timestamp_val,
                    "open": open_val,
                    "high": high_val,
                    "low": low_val,
                    "close": close_val,
                    "volume": vol_val,
                })
        return records

    @staticmethod
    def _compute_quality_score(candles: list[Candle], timeframe: str) -> float:
        """Calculate quality score (100% minus gap penalties)."""
        if len(candles) <= 1:
            return 100.0

        intervals = {
            "M1": 60, "M5": 300, "M15": 900, "M30": 1800,
            "H1": 3600, "H4": 14400, "D1": 86400,
        }
        expected_step = intervals.get(timeframe, 900)
        gaps = 0

        for i in range(1, len(candles)):
            diff = (candles[i].timestamp - candles[i - 1].timestamp).total_seconds()
            if diff > expected_step * 1.5:
                gaps += 1

        gap_ratio = gaps / (len(candles) - 1)
        score = max(0.0, 100.0 - (gap_ratio * 100.0))
        return score
