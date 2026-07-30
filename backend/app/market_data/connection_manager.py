"""Connection Manager — manages provider lifecycle and health.

Architectural decision: The ConnectionManager is the single point of
control for provider connections. It handles:
  1. Connecting/disconnecting providers on startup/shutdown
  2. Health checking and automatic reconnection
  3. Provider registration for multi-provider support

This ensures the rest of the system never directly manages connections
and always gets a healthy provider instance.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from app.market_data.providers.base import BaseProvider
from app.market_data.schemas import ProviderStatus

logger = logging.getLogger(__name__)

# Default health check interval in seconds
HEALTH_CHECK_INTERVAL = 30
# Default reconnection delay in seconds
RECONNECT_DELAY = 5
# Maximum consecutive reconnection attempts before giving up
MAX_RECONNECT_ATTEMPTS = 10


class ConnectionManager:
    """Manages the lifecycle of market data provider connections.

    Supports multiple providers registered by name. Provides health
    monitoring with automatic reconnection on failure.

    Usage:
        manager = ConnectionManager()
        manager.register_provider(mt5_provider)
        await manager.connect_all()
        provider = manager.get_provider("mt5")
    """

    def __init__(self) -> None:
        self._providers: dict[str, BaseProvider] = {}
        self._connected: dict[str, bool] = {}
        self._last_heartbeat: dict[str, datetime | None] = {}
        self._reconnect_attempts: dict[str, int] = {}
        self._health_task: asyncio.Task[None] | None = None
        self._running = False

    def register_provider(self, provider: BaseProvider) -> None:
        """Register a data provider with the connection manager.

        Args:
            provider: A BaseProvider instance to manage.

        Raises:
            ValueError: If a provider with the same name is already registered.
        """
        if provider.name in self._providers:
            msg = f"Provider '{provider.name}' is already registered"
            raise ValueError(msg)

        self._providers[provider.name] = provider
        self._connected[provider.name] = False
        self._last_heartbeat[provider.name] = None
        self._reconnect_attempts[provider.name] = 0
        logger.info("Provider '%s' registered", provider.name)

    def unregister_provider(self, name: str) -> None:
        """Remove a provider from the connection manager."""
        self._providers.pop(name, None)
        self._connected.pop(name, None)
        self._last_heartbeat.pop(name, None)
        self._reconnect_attempts.pop(name, None)

    def get_provider(self, name: str) -> BaseProvider:
        """Get a registered provider by name.

        Raises:
            KeyError: If the provider is not registered.
        """
        if name not in self._providers:
            msg = f"Provider '{name}' is not registered"
            raise KeyError(msg)
        return self._providers[name]

    @property
    def provider_names(self) -> list[str]:
        """Return names of all registered providers."""
        return list(self._providers.keys())

    async def connect_all(self) -> None:
        """Connect all registered providers."""
        for name, provider in self._providers.items():
            try:
                await provider.connect()
                self._connected[name] = True
                self._last_heartbeat[name] = datetime.now(timezone.utc)
                self._reconnect_attempts[name] = 0
                logger.info("Provider '%s' connected", name)
            except ConnectionError as e:
                self._connected[name] = False
                logger.error("Failed to connect provider '%s': %s", name, e)

    async def disconnect_all(self) -> None:
        """Disconnect all providers and stop health monitoring."""
        self._running = False
        if self._health_task is not None:
            self._health_task.cancel()
            try:
                await self._health_task
            except asyncio.CancelledError:
                pass

        for name, provider in self._providers.items():
            try:
                await provider.disconnect()
                self._connected[name] = False
                logger.info("Provider '%s' disconnected", name)
            except Exception as e:
                logger.error("Error disconnecting provider '%s': %s", name, e)

    async def reconnect(self, name: str) -> bool:
        """Attempt to reconnect a specific provider.

        Returns:
            True if reconnection was successful, False otherwise.
        """
        provider = self._providers.get(name)
        if provider is None:
            return False

        attempts = self._reconnect_attempts.get(name, 0)
        if attempts >= MAX_RECONNECT_ATTEMPTS:
            logger.error(
                "Provider '%s' exceeded max reconnection attempts (%d)",
                name,
                MAX_RECONNECT_ATTEMPTS,
            )
            return False

        try:
            await provider.disconnect()
        except Exception:
            pass

        await asyncio.sleep(RECONNECT_DELAY)

        try:
            await provider.connect()
            self._connected[name] = True
            self._last_heartbeat[name] = datetime.now(timezone.utc)
            self._reconnect_attempts[name] = 0
            logger.info("Provider '%s' reconnected", name)
            return True
        except ConnectionError as e:
            self._reconnect_attempts[name] = attempts + 1
            self._connected[name] = False
            logger.error(
                "Reconnection attempt %d for '%s' failed: %s",
                attempts + 1,
                name,
                e,
            )
            return False

    async def check_health(self, name: str) -> ProviderStatus:
        """Check the health of a specific provider.

        Returns:
            ProviderStatus with current connection state.
        """
        provider = self._providers.get(name)
        if provider is None:
            return ProviderStatus(
                provider=name,
                connected=False,
                error="Provider not registered",
            )

        connected = await provider.is_connected()
        self._connected[name] = connected

        if connected:
            self._last_heartbeat[name] = datetime.now(timezone.utc)

        return ProviderStatus(
            provider=name,
            connected=connected,
            last_heartbeat=self._last_heartbeat.get(name),
            error=None if connected else "Disconnected",
        )

    async def check_all_health(self) -> list[ProviderStatus]:
        """Check health of all registered providers."""
        return [
            await self.check_health(name) for name in self._providers
        ]

    def is_connected(self, name: str) -> bool:
        """Check cached connection status (no network call)."""
        return self._connected.get(name, False)

    async def start_health_monitor(
        self, interval: int = HEALTH_CHECK_INTERVAL
    ) -> None:
        """Start background health monitoring with automatic reconnection.

        Args:
            interval: Seconds between health checks.
        """
        self._running = True

        async def _monitor_loop() -> None:
            while self._running:
                for name in self._providers:
                    if not self._connected.get(name, False):
                        logger.warning(
                            "Provider '%s' is down, attempting reconnection",
                            name,
                        )
                        await self.reconnect(name)
                await asyncio.sleep(interval)

        self._health_task = asyncio.create_task(_monitor_loop())
        logger.info("Health monitor started (interval=%ds)", interval)
