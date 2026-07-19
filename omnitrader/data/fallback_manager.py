"""
OmniTrader Smart Fallback Manager — auto-route data requests through
IP-ban-risk-ordered source chains.

Inspired by:
  - Vibe-Trading's 20+ data loader architecture with fallback registry
  - TradingAgents' yfinance + Alpha Vantage + FRED pipeline
  - OpenBB's unified data interface
  - QuantDinger's zero-config data setup
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple

import pandas as pd
import yaml

from omnitrader.core.config import config
from omnitrader.core.logging import get_logger

log = get_logger(__name__, component="fallback_manager")


# ---------------------------------------------------------------------------
# Types
# ---------------------------------------------------------------------------

@dataclass
class SourceDefinition:
    """Single entry in a fallback chain."""
    name: str
    source_type: str             # rest, web, file
    priority: int
    free: bool = True
    requires: Optional[str] = None
    timeout_seconds: int = 15
    description: str = ""
    note: str = ""
    format: str = ""
    kwargs: Dict[str, Any] = field(default_factory=dict)


@dataclass
class FallbackResult:
    """Result from a single source attempt in the chain."""
    success: bool
    data: Optional[pd.DataFrame] = None
    source_name: str = ""
    error: str = ""
    elapsed_ms: float = 0.0


# ---------------------------------------------------------------------------
# Market Detector
# ---------------------------------------------------------------------------

def detect_market(ticker: str) -> str:
    """
    Detect market chain from ticker symbol.

    Rules:
      - Suffix matching (AAPL → us, 0700.HK → hk, RELIANCE.NS → india)
      - Prefix matching (BTC-USD → crypto, ^GSPC → macro)
      - Default → us
    """
    ticker_upper = ticker.upper().strip()

    # Suffix-based
    _SUFFIX_MAP = {
        ".HK": "hk", ".T": "jp", ".L": "uk", ".TO": "ca",
        ".V": "ca", ".NS": "india", ".SS": "cn", ".SZ": "cn", ".SI": "cn",
    }
    for suffix, market in _SUFFIX_MAP.items():
        if ticker_upper.endswith(suffix):
            return market

    # Prefix-based
    if ticker_upper.startswith("^"):
        return "macro"

    _CRYPTO_PREFIXES = ("BTC", "ETH", "XRP", "SOL", "ADA", "DOT", "DOGE")
    if ticker_upper.startswith(_CRYPTO_PREFIXES) or ticker_upper.endswith("-USD"):
        return "crypto"

    # Forex pattern: XXXYYY=X
    if "=X" in ticker_upper and len(ticker_upper) == 8:
        return "forex"

    return "us"


# ---------------------------------------------------------------------------
# Chain Loader
# ---------------------------------------------------------------------------

def _load_chains() -> Dict[str, List[dict]]:
    """Load fallback chains from YAML config."""
    chain_paths = [
        Path("omnitrader/data/fallback_chains.yaml"),
        Path("data/fallback_chains.yaml"),
        config.home_dir / "fallback_chains.yaml",
    ]
    for path in chain_paths:
        if path.exists():
            with open(path) as f:
                data = yaml.safe_load(f)
                return data.get("chains", {})
    log.warning("No fallback_chains.yaml found. Using built-in defaults.")
    return {}


# ---------------------------------------------------------------------------
# Source Registry — maps source names to fetch functions
# ---------------------------------------------------------------------------

class SourceRegistry:
    """
    Registry of data-fetching functions, keyed by source name.
    Extensible: call register() to add custom sources at runtime.
    """

    def __init__(self):
        self._sources: Dict[str, Callable] = {}
        self._init_defaults()

    def _init_defaults(self):
        """Register built-in source fetchers."""
        self._sources["yfinance"] = self._fetch_yfinance
        self._sources["ccxt"] = self._fetch_ccxt
        self._sources["local_cache"] = self._fetch_cache

    def register(self, name: str, fetcher: Callable):
        """Add a custom fetcher at runtime."""
        self._sources[name] = fetcher

    def get(self, name: str) -> Optional[Callable]:
        return self._sources.get(name)

    @staticmethod
    def _fetch_yfinance(ticker: str, **kwargs) -> pd.DataFrame:
        import yfinance as yf
        period = kwargs.get("period", "3mo")
        interval = kwargs.get("interval", "1d")
        stock = yf.Ticker(ticker)
        df = stock.history(period=period, interval=interval)
        if df.empty:
            raise ValueError(f"yfinance returned empty for {ticker}")
        return df

    @staticmethod
    def _fetch_ccxt(ticker: str, **kwargs) -> pd.DataFrame:
        """Fetch crypto OHLCV via CCXT first available exchange."""
        try:
            import ccxt
        except ImportError:
            raise ValueError("ccxt not installed. Run: pip install ccxt")

        # Try exchanges in priority order for this pair
        exchanges = ["okx", "binance", "kraken", "bybit", "coinbase"]
        last_error = ""
        for exchange_id in exchanges:
            try:
                exchange_class = getattr(ccxt, exchange_id)
                exchange = exchange_class()
                # Convert ticker to exchange format
                symbol = ticker.replace("-", "/")
                if "/" not in symbol:
                    symbol = f"{symbol}/USDT"
                ohlcv = exchange.fetch_ohlcv(symbol, timeframe=kwargs.get("interval", "1d"))
                if not ohlcv:
                    continue
                df = pd.DataFrame(
                    ohlcv,
                    columns=["timestamp", "open", "high", "low", "close", "volume"],
                )
                df["timestamp"] = pd.to_datetime(df["timestamp"], unit="ms")
                df.set_index("timestamp", inplace=True)
                return df
            except Exception as e:
                last_error = str(e)
                continue
        raise ValueError(f"All CCXT sources failed for {ticker}: {last_error}")

    @staticmethod
    def _fetch_cache(ticker: str, **kwargs) -> pd.DataFrame:
        """Load from local parquet cache."""
        from omnitrader.data.cache import DataCache
        cache = DataCache()
        df = cache.get(ticker, kwargs.get("chain", "us"))
        if df is None:
            raise ValueError(f"No cached data for {ticker}")
        return df


# ---------------------------------------------------------------------------
# Smart Fallback Manager
# ---------------------------------------------------------------------------

_source_registry = SourceRegistry()


def register_source(name: str, fetcher: Callable):
    """Public API: register a custom data fetcher."""
    _source_registry.register(name, fetcher)


def get_source(name: str) -> Optional[Callable]:
    """Public API: get a registered fetcher by name."""
    return _source_registry.get(name)


class SmartFallbackManager:
    """
    Auto-route data requests through IP-ban-risk-ordered chains.

    Usage:
        fm = SmartFallbackManager()
        df = fm.get_ohlcv("AAPL")
        df = fm.get_ohlcv("0700.HK")  # auto-detects HK market
        df = fm.get_ohlcv("BTC-USD")  # auto-detects crypto market
    """

    def __init__(self):
        self._chains_raw = _load_chains()
        self._detection = self._load_detection_rules()
        self._cache_enabled = True

    def _load_detection_rules(self) -> dict:
        """Load market detection rules from YAML."""
        chain_paths = [
            Path("omnitrader/data/fallback_chains.yaml"),
            Path("data/fallback_chains.yaml"),
        ]
        for path in chain_paths:
            if path.exists():
                with open(path) as f:
                    return yaml.safe_load(f).get("detection", {})
        return {}

    def get_chain(self, ticker: str, chain: Optional[str] = None) -> List[dict]:
        """
        Get the ordered source chain for a ticker.

        Args:
            ticker: Symbol to analyze
            chain: Override chain name (us, crypto, hk, etc.)
                   If None, auto-detect from ticker.

        Returns:
            Ordered list of source definitions
        """
        market = chain or detect_market(ticker)
        chain_name = f"chain_{market}" if market in self._chains_raw else market

        sources = self._chains_raw.get(market, self._chains_raw.get("us", []))
        if not sources:
            log.warning(f"No chain found for market '{market}', falling back to 'us'")
            sources = self._chains_raw.get("us", [])

        return sorted(sources, key=lambda s: s.get("priority", 99))

    def get_ohlcv(
        self,
        ticker: str,
        period: str = "3mo",
        interval: str = "1d",
        chain: Optional[str] = None,
        raise_on_failure: bool = False,
    ) -> pd.DataFrame:
        """
        Fetch OHLCV data, trying each source in the chain until one succeeds.

        Args:
            ticker: Symbol to fetch
            period: Time period (3mo, 1y, 5y, max)
            interval: Bar interval (1d, 1h, 5m, etc.)
            chain: Override market chain
            raise_on_failure: If True, raise on total failure instead of returning empty

        Returns:
            OHLCV DataFrame with columns [open, high, low, close, volume]
        """
        market = chain or detect_market(ticker)
        sources = self.get_chain(ticker, chain=market)

        if not sources:
            raise ValueError(f"No data sources configured for market '{market}' ({ticker})")

        log.info(
            f"Fetching {ticker} via {market} chain ({len(sources)} sources)",
            extra={"ticker": ticker, "market": market, "chain_len": len(sources)},
        )

        last_error = ""
        for source_def in sources:
            source_name = source_def["name"]
            fetcher = _source_registry.get(source_name)

            if fetcher is None:
                # Skip unknown sources — they need custom registration
                log.debug(f"Source '{source_name}' not registered, skipping")
                continue

            try:
                import time
                start = time.time()
                df = fetcher(ticker, period=period, interval=interval)
                elapsed = (time.time() - start) * 1000

                if df is not None and not df.empty:
                    log.info(
                        f"Got {ticker} data from '{source_name}' in {elapsed:.0f}ms",
                        extra={"ticker": ticker, "source": source_name, "elapsed_ms": elapsed},
                    )
                    return df
                else:
                    log.debug(f"Source '{source_name}' returned empty for {ticker}")
                    last_error = f"empty from {source_name}"

            except Exception as e:
                last_error = f"{source_name}: {e}"
                log.debug(
                    f"Source '{source_name}' failed for {ticker}: {e}",
                    extra={"ticker": ticker, "source": source_name},
                )
                continue

        # All sources exhausted
        msg = f"All sources failed for {ticker} in '{market}' chain. Last error: {last_error}"
        if raise_on_failure:
            raise ValueError(msg)
        log.warning(msg)
        return pd.DataFrame()

    def get_chain_status(self, ticker: str, chain: Optional[str] = None) -> List[dict]:
        """
        Report which sources are available for a ticker without fetching data.
        Useful for diagnostics and health checks.
        """
        sources = self.get_chain(ticker, chain)
        status = []
        for src in sources:
            name = src["name"]
            fetcher = _source_registry.get(name)
            status.append({
                "name": name,
                "available": fetcher is not None,
                "requires": src.get("requires", ""),
                "priority": src.get("priority", 99),
                "free": src.get("free", True),
            })
        return status

    @property
    def registered_sources(self) -> List[str]:
        """List all registered source names."""
        return list(_source_registry._sources.keys())


# ---------------------------------------------------------------------------
# Convenience wrapper — integrate with existing MarketDataHub
# ---------------------------------------------------------------------------

_singleton: Optional[SmartFallbackManager] = None


def get_fallback_manager() -> SmartFallbackManager:
    """Get or create the singleton fallback manager."""
    global _singleton
    if _singleton is None:
        _singleton = SmartFallbackManager()
    return _singleton


def fetch_with_fallback(
    ticker: str,
    period: str = "3mo",
    interval: str = "1d",
    chain: Optional[str] = None,
) -> pd.DataFrame:
    """Quick one-shot fetch with smart fallback."""
    return get_fallback_manager().get_ohlcv(ticker, period, interval, chain)
