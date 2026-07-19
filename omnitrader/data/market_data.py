"""
OmniTrader Market Data Hub — Multi-source data acquisition with fallback chain.

Inspired by:
  - Vibe-Trading's 20+ data loader architecture with fallback registry
  - TradingAgents' yfinance + Alpha Vantage + FRED pipeline
  - OpenBB's unified data interface
  - QuantDinger's zero-config data setup
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import pandas as pd

from omnitrader.core.config import config
from omnitrader.core.exceptions import DataFetchError, DataNormalizationError
from omnitrader.core.logging import get_logger
from omnitrader.data.cache import DataCache
from omnitrader.data.fallback_manager import (
    SmartFallbackManager,
    detect_market,
    register_source,
    fetch_with_fallback,
)
from omnitrader.data.providers import ProviderRegistry, YFinanceProvider
from omnitrader.data.quality import DataQualityDiagnostics, assess_ohlcv, normalize_ohlcv
from omnitrader.schemas.models import DataMetadata, MarketSnapshot, OHLCVBar

log = get_logger(__name__, component="data_hub")


# ---------------------------------------------------------------------------
# Data fetchers
# ---------------------------------------------------------------------------

def _fetch_yfinance(ticker: str, period: str = "3mo", interval: str = "1d") -> pd.DataFrame:
    """
    Primary free data source — yfinance.
    Used by TradingAgents, QuantDinger, and Vibe-Trading as default loader.
    """
    try:
        df = YFinanceProvider().get_ohlcv(ticker, period=period, interval=interval)
        if df.empty:
            raise DataFetchError(f"yfinance returned empty data for {ticker}")
        return df
    except Exception as e:
        raise DataFetchError(f"yfinance fetch failed for {ticker}: {e}") from e


def _fetch_info_yfinance(ticker: str) -> Dict[str, Any]:
    """Fetch fundamental info via yfinance — PE, market cap, etc."""
    try:
        import yfinance as yf
        stock = yf.Ticker(ticker)
        info = stock.info or {}
        return info
    except Exception:
        return {}


def _fetch_news_rss(ticker: str, max_items: int = 10) -> List[Dict[str, str]]:
    """
    Free RSS news fetcher — no API key required.
    Uses Google News RSS as primary source.
    """
    try:
        import feedparser
        url = f"https://news.google.com/rss/search?q={ticker}+stock&hl=en-US&gl=US&ceid=US:en"
        feed = feedparser.parse(url)
        articles = []
        for entry in feed.entries[:max_items]:
            articles.append({
                "title": entry.get("title", ""),
                "link": entry.get("link", ""),
                "published": entry.get("published", ""),
                "source": entry.get("source", {}).get("title", ""),
            })
        return articles
    except ImportError:
        log.warning("feedparser not installed, news will be empty")
        return []
    except Exception as e:
        log.warning(f"RSS news fetch failed for {ticker}: {e}")
        return []


# ---------------------------------------------------------------------------
# MarketDataHub — main interface
# ---------------------------------------------------------------------------

class MarketDataHub:
    """
    Unified market data interface with smart fallback chain.

    Providers are selected through a multi-tier system:
      1. SmartFallbackManager — tries IP-ban-risk-ordered chain per market
      2. ProviderRegistry — legacy provider fallback (yfinance default)

    Inspired by Vibe-Trading's 20+ data loader architecture.
    """

    def __init__(
        self,
        registry: Optional[ProviderRegistry] = None,
        fallback_manager: Optional[SmartFallbackManager] = None,
    ):
        self._cache = DataCache(ttl_seconds=config.cache_ttl_seconds)
        self._registry = registry or ProviderRegistry()
        if self._registry.get("yfinance") is None:
            self._registry.register(YFinanceProvider())
        self._diagnostics: Dict[str, DataQualityDiagnostics] = {}
        self._fallback = fallback_manager or SmartFallbackManager()
        self._init_smart_fallback()
        log.info("MarketDataHub initialized", extra={
            "component": "data_hub",
            "primary": config.data_primary,
        })

    def _init_smart_fallback(self):
        """Register yfinance with the smart fallback manager's source registry."""
        try:
            from omnitrader.data.fallback_manager import register_source
            register_source("yfinance", self._fetch_via_yfinance)
            log.debug("Registered yfinance as smart fallback source")
        except Exception as e:
            log.debug(f"Could not register yfinance source: {e}")

    @staticmethod
    def _fetch_via_yfinance(ticker: str, **kwargs) -> pd.DataFrame:
        """Wrapper for yfinance that works with SmartFallbackManager."""
        provider = YFinanceProvider()
        period = kwargs.get("period", "3mo")
        interval = kwargs.get("interval", "1d")
        return provider.get_ohlcv(ticker, period=period, interval=interval)

    def get_ohlcv(
        self,
        ticker: str,
        period: str = "3mo",
        interval: str = "1d",
        smart_fallback: bool = True,
    ) -> pd.DataFrame:
        """
        Fetch OHLCV data with caching and multi-tier fallback.

        Tries:
          1. Cache hit
          2. SmartFallbackManager (per-market chain with 10+ sources)
          3. Legacy ProviderRegistry (yfinance default)

        Args:
            ticker: Symbol to fetch
            period: Time period (3mo, 1y, 5y, max)
            interval: Bar interval (1d, 1h, 5m, etc.)
            smart_fallback: If True, use SmartFallbackManager first

        Returns:
            DataFrame with columns: open, high, low, close, volume
        """
        cache_key = f"ohlcv:{ticker}:{period}:{interval}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            log.debug(f"Cache hit for {ticker}", extra={"ticker": ticker})
            return cached

        market = detect_market(ticker)

        # Tier 1: Smart fallback (multi-source per-market chain)
        if smart_fallback:
            try:
                df = self._fallback.get_ohlcv(
                    ticker, period=period, interval=interval
                )
                if df is not None and not df.empty:
                    quality_df = normalize_ohlcv(df, ticker=ticker)
                    diagnostics = assess_ohlcv(
                        quality_df,
                        ticker=ticker,
                        provider=f"smart_fallback:{market}",
                        interval=interval,
                    )
                    self._diagnostics[cache_key] = diagnostics
                    self._cache.set(cache_key, quality_df)
                    log.info(
                        f"Fetched {len(quality_df)} bars for {ticker} via smart fallback chain",
                        extra={
                            "ticker": ticker,
                            "market": market,
                            "quality_score": diagnostics.quality_score,
                            "component": "data_hub",
                        },
                    )
                    return quality_df
            except Exception as e:
                log.debug(
                    f"Smart fallback chain failed for {ticker} ({market}): {e}",
                    extra={"ticker": ticker, "market": market},
                )

        # Tier 2: Legacy ProviderRegistry fallback
        attempts = self._registry.candidates(
            primary=config.data_primary,
            fallback=config.data_fallback,
        )
        if not attempts:
            raise DataFetchError("No configured market data providers are registered")

        errors = []
        for provider_name, provider in attempts:
            try:
                raw = provider.get_ohlcv(ticker, period=period, interval=interval)
                df = normalize_ohlcv(raw, ticker=ticker)
                diagnostics = assess_ohlcv(
                    df,
                    ticker=ticker,
                    provider=provider_name,
                    interval=interval,
                )
                integrity_issues = [issue for issue in diagnostics.issues if issue != "stale_data"]
                if integrity_issues:
                    raise DataNormalizationError(
                        f"integrity check failed: {', '.join(integrity_issues)}"
                    )
                self._diagnostics[cache_key] = diagnostics
                self._cache.set(cache_key, df)
                log.info(
                    f"Fetched {len(df)} bars for {ticker}",
                    extra={
                        "ticker": ticker,
                        "provider": provider_name,
                        "quality_score": diagnostics.quality_score,
                        "stale": diagnostics.stale,
                        "component": "data_hub",
                    },
                )
                return df
            except Exception as exc:
                errors.append(f"{provider_name}: {exc}")
                log.warning(
                    f"Market data provider failed for {ticker}: {provider_name}: {exc}",
                    extra={"ticker": ticker, "provider": provider_name},
                )
        raise DataFetchError(f"All market data providers failed for {ticker}: {'; '.join(errors)}")

    def get_quality(
        self, ticker: str, period: str = "3mo", interval: str = "1d"
    ) -> Optional[DataQualityDiagnostics]:
        """Return diagnostics for the most recently fetched OHLCV response."""
        self.get_ohlcv(ticker, period=period, interval=interval)
        return self._diagnostics.get(f"ohlcv:{ticker}:{period}:{interval}")

    @property
    def providers(self) -> ProviderRegistry:
        """The registry, allowing applications to add optional providers."""
        return self._registry

    def get_snapshot(self, ticker: str) -> MarketSnapshot:
        """
        Build a complete market snapshot — price, volume, fundamentals.
        This is the primary input to all AI agents.
        """
        cache_key = f"snapshot:{ticker}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        # Fetch price data
        df = self.get_ohlcv(ticker, period="3mo", interval="1d")

        # Fetch fundamentals when the selected provider supports them.
        provider = self._registry.get(config.data_primary)
        info = provider.get_info(ticker) if isinstance(provider, YFinanceProvider) else {}

        # Build bars list
        bars = []
        for idx, row in df.tail(60).iterrows():
            bars.append(OHLCVBar(
                timestamp=idx.to_pydatetime() if hasattr(idx, 'to_pydatetime') else datetime.now(),
                open=float(row.get("open", 0)),
                high=float(row.get("high", 0)),
                low=float(row.get("low", 0)),
                close=float(row.get("close", 0)),
                volume=float(row.get("volume", 0)),
                ticker=ticker,
            ))

        current_price = float(df["close"].iloc[-1])
        prev_close = float(df["close"].iloc[-2]) if len(df) > 1 else current_price

        quality = self.get_quality(ticker, period="3mo", interval="1d")
        metadata = DataMetadata(
            provider=quality.provider if quality else config.data_primary,
            fetched_at=datetime.now(timezone.utc),
            latest_timestamp=quality.latest_timestamp if quality else None,
            timezone=quality.timezone if quality else "UTC",
            quality_score=quality.quality_score if quality else 0.0,
            stale=quality.stale if quality else False,
            issues=quality.issues if quality else [],
        )

        snapshot = MarketSnapshot(
            ticker=ticker,
            current_price=current_price,
            prev_close=prev_close,
            day_change_pct=((current_price - prev_close) / prev_close * 100)
            if prev_close > 0 else 0.0,
            volume=float(df["volume"].iloc[-1]) if "volume" in df.columns else 0.0,
            avg_volume_20d=float(df["volume"].tail(20).mean())
            if "volume" in df.columns else 0.0,
            market_cap=info.get("marketCap"),
            pe_ratio=info.get("trailingPE"),
            beta=info.get("beta"),
            high_52w=info.get("fiftyTwoWeekHigh"),
            low_52w=info.get("fiftyTwoWeekLow"),
            bars=bars,
            data_metadata=metadata,
        )

        self._cache.set(cache_key, snapshot)
        return snapshot

    def get_news(self, ticker: str, max_items: int = 10) -> List[Dict[str, str]]:
        """Fetch recent news headlines for a ticker."""
        cache_key = f"news:{ticker}"
        cached = self._cache.get(cache_key)
        if cached is not None:
            return cached

        articles = _fetch_news_rss(ticker, max_items=max_items)
        self._cache.set(cache_key, articles)
        return articles

    def get_multiple(self, tickers: List[str]) -> Dict[str, MarketSnapshot]:
        """Fetch snapshots for multiple tickers."""
        results = {}
        for ticker in tickers:
            try:
                results[ticker] = self.get_snapshot(ticker)
            except DataFetchError as e:
                log.error(f"Failed to fetch {ticker}: {e}", extra={"ticker": ticker})
        return results


    def get_fallback_status(self, ticker: str) -> Dict[str, Any]:
        """
        Report which data sources are available for a ticker.
        Useful for diagnostics and health checks without fetching.
        """
        market = detect_market(ticker)
        chain = self._fallback.get_chain(ticker)
        sources = []
        for src in chain:
            sources.append({
                "name": src.get("name", "?"),
                "priority": src.get("priority", 99),
                "free": src.get("free", True),
                "requires": src.get("requires", ""),
            })
        return {
            "ticker": ticker,
            "detected_market": market,
            "chain_sources": sources,
            "registered_providers": self._registry.names(),
        }


# Module-level singleton
market_data = MarketDataHub()
