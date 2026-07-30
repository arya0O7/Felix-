"""Symbol Manager — symbol discovery, caching, and metadata management.

Architectural decision: The SymbolManager acts as a local cache of symbol
metadata fetched from providers. This avoids repeated API calls to the
provider for symbol information that changes infrequently. The cache is
invalidated on explicit refresh or on a configurable TTL.

Symbol metadata is provider-agnostic after normalization — downstream
code always works with our canonical SymbolInfo schema.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from app.market_data.providers.base import BaseProvider
from app.market_data.schemas import SymbolInfo

logger = logging.getLogger(__name__)

# Default cache TTL in seconds (5 minutes)
DEFAULT_CACHE_TTL = 300


class SymbolManager:
    """Manages symbol metadata from providers with local caching.

    Usage:
        manager = SymbolManager(provider)
        await manager.refresh()
        symbols = manager.get_all_symbols()
        eurusd = manager.get_symbol("EURUSD")
    """

    def __init__(
        self,
        provider: BaseProvider,
        cache_ttl: int = DEFAULT_CACHE_TTL,
    ) -> None:
        self._provider = provider
        self._cache_ttl = cache_ttl
        self._symbols: dict[str, SymbolInfo] = {}
        self._last_refresh: datetime | None = None

    async def refresh(self) -> int:
        """Refresh the symbol cache from the provider.

        Returns:
            Number of symbols loaded.
        """
        try:
            symbols = await self._provider.get_symbols()
            self._symbols = {s.name: s for s in symbols}
            self._last_refresh = datetime.now(timezone.utc)
            logger.info(
                "Symbol cache refreshed: %d symbols from '%s'",
                len(self._symbols),
                self._provider.name,
            )
            return len(self._symbols)
        except Exception as e:
            logger.error("Failed to refresh symbols: %s", e)
            return 0

    def is_cache_valid(self) -> bool:
        """Check if the symbol cache is still within TTL."""
        if self._last_refresh is None:
            return False
        elapsed = (datetime.now(timezone.utc) - self._last_refresh).total_seconds()
        return elapsed < self._cache_ttl

    async def ensure_fresh(self) -> None:
        """Refresh the cache if it has expired."""
        if not self.is_cache_valid():
            await self.refresh()

    def get_all_symbols(self) -> list[SymbolInfo]:
        """Return all cached symbols."""
        return list(self._symbols.values())

    def get_symbol(self, name: str) -> SymbolInfo | None:
        """Look up a symbol by name.

        Returns:
            SymbolInfo if found, None otherwise.
        """
        return self._symbols.get(name)

    def search_symbols(self, query: str) -> list[SymbolInfo]:
        """Search symbols by name or description substring.

        The search is case-insensitive.
        """
        query_upper = query.upper()
        return [
            s for s in self._symbols.values()
            if query_upper in s.name.upper()
            or query_upper in s.description.upper()
        ]

    def get_symbols_by_category(self, category: str) -> list[SymbolInfo]:
        """Filter symbols by category (e.g., "Forex", "Metals")."""
        category_lower = category.lower()
        return [
            s for s in self._symbols.values()
            if s.category.lower() == category_lower
        ]

    @property
    def symbol_count(self) -> int:
        """Number of symbols in the cache."""
        return len(self._symbols)

    @property
    def last_refresh(self) -> datetime | None:
        """Timestamp of the last cache refresh."""
        return self._last_refresh
