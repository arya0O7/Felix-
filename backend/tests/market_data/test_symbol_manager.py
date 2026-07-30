"""Tests for the Symbol Manager."""

import pytest

from app.market_data.providers.mock import MockProvider
from app.market_data.symbol_manager import SymbolManager


@pytest.fixture
async def symbol_manager() -> SymbolManager:
    provider = MockProvider()
    await provider.connect()
    return SymbolManager(provider)


class TestSymbolManager:
    """Test symbol management operations."""

    @pytest.mark.asyncio
    async def test_refresh_loads_symbols(self, symbol_manager: SymbolManager) -> None:
        count = await symbol_manager.refresh()
        assert count > 0
        assert symbol_manager.symbol_count == count

    @pytest.mark.asyncio
    async def test_get_all_symbols(self, symbol_manager: SymbolManager) -> None:
        await symbol_manager.refresh()
        symbols = symbol_manager.get_all_symbols()
        assert len(symbols) > 0
        names = [s.name for s in symbols]
        assert "EURUSD" in names

    @pytest.mark.asyncio
    async def test_get_symbol(self, symbol_manager: SymbolManager) -> None:
        await symbol_manager.refresh()
        symbol = symbol_manager.get_symbol("EURUSD")
        assert symbol is not None
        assert symbol.name == "EURUSD"

    @pytest.mark.asyncio
    async def test_get_symbol_not_found(self, symbol_manager: SymbolManager) -> None:
        await symbol_manager.refresh()
        symbol = symbol_manager.get_symbol("NONEXISTENT")
        assert symbol is None

    @pytest.mark.asyncio
    async def test_search_symbols(self, symbol_manager: SymbolManager) -> None:
        await symbol_manager.refresh()
        results = symbol_manager.search_symbols("EUR")
        assert len(results) >= 1
        assert any(s.name == "EURUSD" for s in results)

    @pytest.mark.asyncio
    async def test_search_by_description(self, symbol_manager: SymbolManager) -> None:
        await symbol_manager.refresh()
        results = symbol_manager.search_symbols("Gold")
        assert len(results) >= 1

    @pytest.mark.asyncio
    async def test_get_symbols_by_category(self, symbol_manager: SymbolManager) -> None:
        await symbol_manager.refresh()
        forex = symbol_manager.get_symbols_by_category("Forex")
        assert len(forex) >= 2

    @pytest.mark.asyncio
    async def test_cache_validity(self, symbol_manager: SymbolManager) -> None:
        assert symbol_manager.is_cache_valid() is False
        await symbol_manager.refresh()
        assert symbol_manager.is_cache_valid() is True

    @pytest.mark.asyncio
    async def test_ensure_fresh(self, symbol_manager: SymbolManager) -> None:
        await symbol_manager.ensure_fresh()
        assert symbol_manager.is_cache_valid() is True
        # Second call should use cache
        count = symbol_manager.symbol_count
        assert count > 0
