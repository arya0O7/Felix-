"""Provider contracts and registry for market data sources."""

from __future__ import annotations

from collections import OrderedDict
from threading import RLock
from typing import Any, Callable, Dict, Iterable, List, Optional, Protocol, Tuple, runtime_checkable

import pandas as pd


@runtime_checkable
class MarketDataProvider(Protocol):
    """Minimal contract implemented by an OHLCV data source."""

    name: str

    def get_ohlcv(
        self, ticker: str, period: str = "3mo", interval: str = "1d"
    ) -> pd.DataFrame:
        ...


class YFinanceProvider:
    """The default provider, with injectable callables for testing and reuse."""

    name = "yfinance"

    def __init__(
        self,
        fetcher: Optional[Callable[..., pd.DataFrame]] = None,
        info_fetcher: Optional[Callable[[str], Dict[str, Any]]] = None,
    ):
        self._fetcher = fetcher or self._fetch
        self._info_fetcher = info_fetcher or self._fetch_info

    @staticmethod
    def _fetch(ticker: str, period: str = "3mo", interval: str = "1d") -> pd.DataFrame:
        try:
            import yfinance as yf
        except ImportError as exc:
            raise RuntimeError("yfinance not installed. Run: pip install yfinance") from exc
        stock = yf.Ticker(ticker)
        return stock.history(period=period, interval=interval)

    @staticmethod
    def _fetch_info(ticker: str) -> Dict[str, Any]:
        try:
            import yfinance as yf
            return yf.Ticker(ticker).info or {}
        except Exception:
            return {}

    def get_ohlcv(self, ticker: str, period: str = "3mo", interval: str = "1d") -> pd.DataFrame:
        return self._fetcher(ticker, period=period, interval=interval)

    def get_info(self, ticker: str) -> Dict[str, Any]:
        return self._info_fetcher(ticker)


class ProviderRegistry:
    """Thread-safe named provider registry with deterministic lookup order."""

    def __init__(self, providers: Optional[Iterable[MarketDataProvider]] = None):
        self._providers: "OrderedDict[str, MarketDataProvider]" = OrderedDict()
        self._lock = RLock()
        for provider in providers or ():
            self.register(provider)

    def register(
        self, provider: MarketDataProvider, name: Optional[str] = None, replace: bool = True
    ) -> MarketDataProvider:
        provider_name = name or getattr(provider, "name", provider.__class__.__name__.lower())
        if not provider_name:
            raise ValueError("A provider name is required")
        with self._lock:
            if not replace and provider_name in self._providers:
                raise ValueError(f"Provider already registered: {provider_name}")
            self._providers[provider_name] = provider
        return provider

    def unregister(self, name: str) -> None:
        with self._lock:
            self._providers.pop(name, None)

    def get(self, name: str) -> Optional[MarketDataProvider]:
        with self._lock:
            return self._providers.get(name)

    def names(self) -> List[str]:
        with self._lock:
            return list(self._providers)

    def candidates(self, primary: str = "yfinance", fallback: Optional[str] = None) -> List[Tuple[str, MarketDataProvider]]:
        names: List[str] = []
        for name in (primary, fallback):
            if name and name not in names:
                names.append(name)
        with self._lock:
            return [(name, self._providers[name]) for name in names if name in self._providers]
