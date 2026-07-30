"""Replay Controller — Execution Loop Orchestrator for Historical Market Replays.

Controls playback, virtual time step progression, mode triggers, speed multipliers,
and event publishing.
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from datetime import datetime
from typing import Any

from app.core import clock
from app.events.bus import EventBus
from app.market_data.events import MarketDataEventPublisher
from app.replay.dataset import DatasetManager
from app.replay.journal import SimulationJournal
from app.replay.snapshots import SnapshotSystem
from app.shared.contracts.candle import Candle
from app.shared.contracts.events import DomainEventType
from app.shared.contracts.replay import (
    ReplayMode,
    ReplaySpeed,
    ReplayStartRequest,
    ReplayState,
    ReplayStatus,
)

logger = logging.getLogger(__name__)


class ReplayController:
    """Master controller managing simulation playback loop and state transitions."""

    def __init__(
        self,
        event_bus: EventBus,
        dataset_manager: DatasetManager,
        journal: SimulationJournal,
        snapshots: SnapshotSystem,
    ) -> None:
        self.event_bus = event_bus
        self.dataset_manager = dataset_manager
        self.journal = journal
        self.snapshots = snapshots
        self.publisher = MarketDataEventPublisher(event_bus)

        self._state = ReplayState(replay_id=str(uuid.uuid4()))
        self._candles: list[Candle] = []
        self._current_index: int = 0
        self._loop_task: asyncio.Task | None = None
        self._pause_event = asyncio.Event()
        self._pause_event.set()  # Default to unpaused

        self._register_mode_listeners()

    @property
    def state(self) -> ReplayState:
        """Get current operational state."""
        return self._state

    async def start(self, request: ReplayStartRequest) -> ReplayState:
        """Start a new replay session with specified dataset and settings."""
        if self._state.status == ReplayStatus.PLAYING:
            await self.stop()

        dataset = await self.dataset_manager.get_dataset(request.dataset_id)
        if not dataset:
            raise ValueError(f"Dataset with ID '{request.dataset_id}' not found.")

        self._candles = await self.dataset_manager.get_dataset_candles(request.dataset_id)
        if not self._candles:
            raise ValueError(f"Dataset '{request.dataset_id}' has no candles.")

        replay_id = str(uuid.uuid4())
        self.journal.set_replay_id(replay_id)

        # Seek to start timestamp if requested
        self._current_index = 0
        if request.start_timestamp:
            for idx, c in enumerate(self._candles):
                if c.timestamp >= request.start_timestamp:
                    self._current_index = idx
                    break

        total_candles = len(self._candles)
        initial_status = ReplayStatus.PAUSED if request.mode == ReplayMode.STEP else ReplayStatus.PLAYING

        self._state = ReplayState(
            replay_id=replay_id,
            dataset_id=request.dataset_id,
            symbol=dataset.symbol,
            timeframe=dataset.timeframe,
            status=initial_status,
            mode=request.mode,
            speed=request.speed,
            current_timestamp=self._candles[self._current_index].timestamp if self._candles else None,
            processed_candles=self._current_index,
            total_candles=total_candles,
            progress_pct=round((self._current_index / total_candles) * 100.0, 2) if total_candles else 0.0,
            started_at=clock.now(),
        )

        if initial_status == ReplayStatus.PAUSED:
            self._pause_event.clear()
        else:
            self._pause_event.set()

        self._loop_task = asyncio.create_task(self._execution_loop())

        logger.info(
            "Started replay %s for dataset %s (candles: %d, mode: %s, speed: %s)",
            replay_id,
            request.dataset_id,
            total_candles,
            request.mode.value,
            request.speed.value,
        )

        return self._state

    async def pause(self) -> ReplayState:
        """Pause playback."""
        if self._state.status == ReplayStatus.PLAYING:
            self._pause_event.clear()
            self._state = self._copy_state(status=ReplayStatus.PAUSED)
            logger.info("Paused replay %s", self._state.replay_id)
        return self._state

    async def resume(self) -> ReplayState:
        """Resume playback."""
        if self._state.status == ReplayStatus.PAUSED:
            self._pause_event.set()
            self._state = self._copy_state(status=ReplayStatus.PLAYING)
            logger.info("Resumed replay %s", self._state.replay_id)
        return self._state

    async def stop(self) -> ReplayState:
        """Stop replay execution."""
        if self._loop_task and not self._loop_task.done():
            self._loop_task.cancel()
            try:
                await self._loop_task
            except asyncio.CancelledError:
                pass

        clock.set_virtual_time(None)
        self.journal.finalize()

        self._state = self._copy_state(
            status=ReplayStatus.STOPPED,
            stopped_at=clock.now(),
        )
        logger.info("Stopped replay %s", self._state.replay_id)
        return self._state

    async def seek(self, target_timestamp: datetime) -> ReplayState:
        """Seek to a specific timestamp in the dataset."""
        if not self._candles:
            raise ValueError("No dataset currently loaded to seek.")

        target_idx = 0
        for idx, c in enumerate(self._candles):
            if c.timestamp >= target_timestamp:
                target_idx = idx
                break

        self._current_index = target_idx
        candle = self._candles[target_idx]
        clock.set_virtual_time(candle.timestamp)

        self._state = self._copy_state(
            current_timestamp=candle.timestamp,
            processed_candles=target_idx,
            progress_pct=round((target_idx / len(self._candles)) * 100.0, 2),
        )

        logger.info("Seeked replay %s to %s (candle index %d)", self._state.replay_id, candle.timestamp, target_idx)
        return self._state

    async def set_speed(self, speed: ReplaySpeed) -> ReplayState:
        """Update playback speed multiplier."""
        self._state = self._copy_state(speed=speed)
        logger.info("Updated replay %s speed to %s", self._state.replay_id, speed.value)
        return self._state

    async def step(self) -> ReplayState:
        """Execute exactly one candle step."""
        if not self._candles or self._current_index >= len(self._candles):
            return self._state

        await self._process_single_candle(self._current_index)
        self._current_index += 1

        if self._current_index >= len(self._candles):
            await self.stop()
            self._state = self._copy_state(status=ReplayStatus.COMPLETED)
        else:
            self._state = self._copy_state(status=ReplayStatus.PAUSED)

        return self._state

    async def _execution_loop(self) -> None:
        """Internal playback loop task."""
        try:
            while self._current_index < len(self._candles):
                await self._pause_event.wait()

                candle = self._candles[self._current_index]
                await self._process_single_candle(self._current_index)

                self._current_index += 1

                # Calculate speed delay
                delay = 0.5 / float(self._state.speed.value)
                if delay > 0.001:
                    await asyncio.sleep(delay)

                if self._state.mode == ReplayMode.STEP:
                    self._pause_event.clear()
                    self._state = self._copy_state(status=ReplayStatus.PAUSED)

            clock.set_virtual_time(None)
            self.journal.finalize()
            self._state = self._copy_state(status=ReplayStatus.COMPLETED, stopped_at=clock.now())
            logger.info("Replay %s completed successfully.", self._state.replay_id)

        except asyncio.CancelledError:
            clock.set_virtual_time(None)
        except Exception as e:
            logger.exception("Error in replay execution loop: %s", e)
            clock.set_virtual_time(None)
            self._state = self._copy_state(status=ReplayStatus.ERROR)

    async def _process_single_candle(self, index: int) -> None:
        """Process and publish events for a single candle."""
        candle = self._candles[index]

        # Update virtual clock
        clock.set_virtual_time(candle.timestamp)

        # Publish NEW_CANDLE event
        await self.publisher.publish_new_candle(
            symbol=candle.symbol,
            timeframe=candle.timeframe,
            timestamp=candle.timestamp,
            open_price=candle.open,
            high=candle.high,
            low=candle.low,
            close=candle.close,
            volume=candle.volume,
            provider="replay",
        )

        total = len(self._candles)
        self._state = self._copy_state(
            current_timestamp=candle.timestamp,
            processed_candles=index + 1,
            progress_pct=round(((index + 1) / total) * 100.0, 2),
            events_emitted=self._state.events_emitted + 1,
        )

    def _register_mode_listeners(self) -> None:
        """Subscribe event handlers to pause playback on DECISION, RISK, or DEBUG modes."""

        async def _on_decision(event) -> None:
            if self._state.mode == ReplayMode.DECISION and self._state.status == ReplayStatus.PLAYING:
                logger.info("Pausing replay due to DECISION mode trigger.")
                await self.pause()

        async def _on_risk_rejection(event) -> None:
            if self._state.mode == ReplayMode.RISK and self._state.status == ReplayStatus.PLAYING:
                logger.info("Pausing replay due to RISK mode rejection trigger.")
                await self.pause()

        async def _on_debug_step(event) -> None:
            if self._state.mode == ReplayMode.DEBUG and self._state.status == ReplayStatus.PLAYING:
                await self.pause()

        self.event_bus.subscribe(DomainEventType.DECISION_CREATED, _on_decision)
        self.event_bus.subscribe(DomainEventType.TRADE_REJECTED, _on_risk_rejection)

    def _copy_state(self, **overrides) -> ReplayState:
        """Create an updated immutable copy of ReplayState."""
        d = self._state.model_dump()
        d.update(overrides)
        return ReplayState(**d)
