"""Connection Manager — broker state machine with auto-reconnect."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone
from typing import Any

from app.broker.contracts.broker import ConnectionState
from app.broker.events import BrokerEventPublisher

logger = logging.getLogger(__name__)


class ConnectionManager:
    """Manages broker connection lifecycle with exponential backoff reconnection.

    States: initializing → connecting → connected → reconnecting → disconnected
    Publishes state changes as events.
    """

    def __init__(self, event_publisher: BrokerEventPublisher) -> None:
        self._publisher = event_publisher
        self._state = ConnectionState.INITIALIZING
        self._reconnect_count = 0
        self._connected_at: datetime | None = None
        self._last_error: str | None = None
        self._connect_lock = asyncio.Lock()
        self._running = False
        self._reconnect_task: asyncio.Task | None = None

    @property
    def state(self) -> ConnectionState:
        return self._state

    @property
    def uptime_seconds(self) -> float:
        if self._connected_at:
            return (datetime.now(timezone.utc) - self._connected_at).total_seconds()
        return 0.0

    def set_state(self, new_state: ConnectionState) -> None:
        old = self._state
        self._state = new_state
        if new_state == ConnectionState.CONNECTED and old != ConnectionState.CONNECTED:
            self._connected_at = datetime.now(timezone.utc)
        logger.info("Broker state: %s → %s", old.value, new_state.value)

    async def start_reconnect_loop(self, connect_fn: Any) -> None:
        """Start background reconnection with exponential backoff."""
        self._running = True
        attempt = 0
        while self._running and self._state in (
            ConnectionState.DISCONNECTED, ConnectionState.RECONNECTING,
        ):
            attempt += 1
            delay = min(5 * (2 ** min(attempt, 6)), 300)  # 5s → 10s → 20s → 40s → 80s → 160s → 300s cap
            logger.info("Reconnect attempt %d in %.1fs", attempt, delay)
            self.set_state(ConnectionState.RECONNECTING)
            await asyncio.sleep(delay)
            try:
                success = await connect_fn()
                if success:
                    self._reconnect_count += 1
                    self._running = False
                    self._last_error = None
                    await self._publisher.publish_connected(login=0, server="")
                    return
            except Exception as e:
                self._last_error = str(e)
                logger.warning("Reconnect attempt %d failed: %s", attempt, e)

    def stop_reconnect(self) -> None:
        self._running = False

    async def log_connection_event(self, state: str, server: str, login: str,
                                   error: str | None = None) -> None:
        """Log connection event (for repository persistence)."""
        self._last_error = error
        if error:
            await self._publisher.publish_error(error)
