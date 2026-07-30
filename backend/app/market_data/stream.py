"""Live Candle Stream — manages real-time candle subscriptions.

Architectural decision: The live stream manages WebSocket or polling
connections to providers for real-time candle data. It normalizes and
validates incoming candles before publishing them through the event bus.

The stream is designed around a subscription model:
  1. Consumer subscribes to (symbol, timeframe) pairs
  2. The stream polls or listens for new candles
  3. New candles are validated and normalized
  4. NEW_CANDLE events are published for downstream consumption

In later phases, the polling mechanism will be replaced with true
WebSocket connections when MT5 streaming is implemented. The subscription
interface remains the same regardless of the underlying transport.
"""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from app.market_data.events import MarketDataEventPublisher
from app.market_data.normalizer import normalize_candle
from app.market_data.providers.base import BaseProvider
from app.market_data.schemas import Candle, StreamSubscription, SymbolInfo
from app.market_data.validator import validate_candle

logger = logging.getLogger(__name__)

# Default polling interval in seconds for live data
DEFAULT_POLL_INTERVAL = 5


class LiveCandleStream:
    """Manages real-time candle subscriptions and streaming.

    Usage:
        stream = LiveCandleStream(provider, publisher)
        stream.subscribe("EURUSD", "M15")
        await stream.start()
        # ... later ...
        await stream.stop()
    """

    def __init__(
        self,
        provider: BaseProvider,
        event_publisher: MarketDataEventPublisher,
        poll_interval: float = DEFAULT_POLL_INTERVAL,
    ) -> None:
        self._provider = provider
        self._publisher = event_publisher
        self._poll_interval = poll_interval
        self._subscriptions: dict[str, StreamSubscription] = {}
        self._latest_candles: dict[str, Candle] = {}
        self._running = False
        self._poll_task: asyncio.Task[None] | None = None
        self._callbacks: list = []

    def subscribe(
        self,
        symbol: str,
        timeframe: str,
        provider_name: str = "mt5",
    ) -> str:
        """Subscribe to live candle updates for a symbol/timeframe.

        Returns:
            A subscription key for later unsubscription.
        """
        sub = StreamSubscription(
            symbol=symbol,
            timeframe=timeframe,
            provider=provider_name,
        )
        key = self._subscription_key(symbol, timeframe)
        self._subscriptions[key] = sub
        logger.info("Subscribed to live stream: %s %s", symbol, timeframe)
        return key

    def unsubscribe(self, symbol: str, timeframe: str) -> None:
        """Remove a subscription."""
        key = self._subscription_key(symbol, timeframe)
        self._subscriptions.pop(key, None)
        self._latest_candles.pop(key, None)
        logger.info("Unsubscribed from live stream: %s %s", symbol, timeframe)

    def add_callback(self, callback: object) -> None:
        """Register a callback for new candle notifications.

        The callback will be called with the Candle object whenever
        a new candle is received and validated.
        """
        self._callbacks.append(callback)

    async def start(self) -> None:
        """Start the live polling loop."""
        if self._running:
            return

        self._running = True
        self._poll_task = asyncio.create_task(self._poll_loop())
        logger.info(
            "Live candle stream started (interval=%.1fs)",
            self._poll_interval,
        )

    async def stop(self) -> None:
        """Stop the live polling loop."""
        self._running = False
        if self._poll_task is not None:
            self._poll_task.cancel()
            try:
                await self._poll_task
            except asyncio.CancelledError:
                pass
        logger.info("Live candle stream stopped")

    async def _poll_loop(self) -> None:
        """Main polling loop that checks for new candles."""
        while self._running:
            try:
                for key, sub in self._subscriptions.items():
                    await self._check_for_new_candle(sub, key)
            except Exception as e:
                logger.error("Error in poll loop: %s", e)

            await asyncio.sleep(self._poll_interval)

    async def _check_for_new_candle(
        self, sub: StreamSubscription, key: str
    ) -> None:
        """Check if a provider has a new candle for the subscription."""
        try:
            candle = await self._provider.get_latest_candle(
                sub.symbol, sub.timeframe
            )
            if candle is None:
                return

            # Check if this is actually a new candle
            if key in self._latest_candles:
                prev = self._latest_candles[key]
                if candle.timestamp <= prev.timestamp:
                    return

            # Validate the candle
            validation = validate_candle(candle)
            if not validation.is_valid:
                logger.warning(
                    "Invalid live candle rejected: %s %s — %s",
                    sub.symbol,
                    sub.timeframe,
                    validation.errors,
                )
                return

            # Normalize the candle
            normalized = normalize_candle(candle)

            # Update cache
            self._latest_candles[key] = normalized

            # Publish event
            await self._publisher.publish_new_candle(
                symbol=normalized.symbol,
                timeframe=normalized.timeframe,
                timestamp=normalized.timestamp,
                open_price=normalized.open,
                high=normalized.high,
                low=normalized.low,
                close=normalized.close,
                volume=normalized.volume,
                provider=normalized.provider,
            )

            # Notify callbacks
            for callback in self._callbacks:
                if callable(callback):
                    await callback(normalized)

        except Exception as e:
            logger.error(
                "Error checking for new candle %s: %s", key, e
            )

    def get_latest_candle(
        self, symbol: str, timeframe: str
    ) -> Candle | None:
        """Get the most recently received candle for a subscription."""
        key = self._subscription_key(symbol, timeframe)
        return self._latest_candles.get(key)

    @property
    def subscription_count(self) -> int:
        """Number of active subscriptions."""
        return len(self._subscriptions)

    @property
    def is_running(self) -> bool:
        """Whether the polling loop is active."""
        return self._running

    @staticmethod
    def _subscription_key(symbol: str, timeframe: str) -> str:
        """Generate a unique key for a subscription."""
        return f"{symbol}:{timeframe}"
