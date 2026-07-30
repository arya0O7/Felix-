"""
OmniTrader OpenBB Adapter — unified data consumption layer.

Inspired by:
  - OpenBB's "connect once, consume everywhere" data platform
  - Vibe-Trading's smart fallback management
  - QuantDinger's provider flexibility

Provides:
  - Equity, crypto, forex, economic, options data through unified API
  - Auto-detection of OpenBB availability
  - Graceful fallback when OpenBB not installed
  - Connect-once pattern: configure once, query anywhere
"""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from omnitrader.core.config import config
from omnitrader.core.logging import get_logger
from omnitrader.core.types import AssetClass

log = get_logger(__name__, component="openbb_adapter")


# ---------------------------------------------------------------------------
# OpenBB availability check
# ---------------------------------------------------------------------------

_HAS_OPENBB: bool = False
_obb = None

try:
    from openbb import obb as _obb_instance
    _obb = _obb_instance
    _HAS_OPENBB = True
    log.info("OpenBB platform detected — using unified data layer")
except ImportError:
    log.info("OpenBB not installed. Install with: pip install openbb")
except Exception as e:
    log.warning(f"OpenBB import failed: {e}. Using fallback sources.")


def openbb_available() -> bool:
    """Check if OpenBB platform is available at runtime."""
    return _HAS_OPENBB


# ---------------------------------------------------------------------------
# Unified Data Adapter
# ---------------------------------------------------------------------------

class OpenBBAdapter:
    """
    Connect-once unified data consumer — wraps OpenBB platform.

    All methods return pandas DataFrame.
    When OpenBB is unavailable, returns empty DataFrame (caller falls through).

    Usage:
        adapter = OpenBBAdapter()
        df = adapter.equity_price_history("AAPL")
        df = adapter.economic_indicator("GDP")
        df = adapter.crypto_price_history("BTC-USD")
    """

    def __init__(self):
        self._available = _HAS_OPENBB
        self._obb = _obb

    # ── Equity ────────────────────────────────────────────

    def equity_price_history(
        self,
        ticker: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        interval: str = "1d",
    ) -> pd.DataFrame:
        """Unified equity price history."""
        if not self._available:
            return pd.DataFrame()

        try:
            end_date = end_date or datetime.now().strftime("%Y-%m-%d")
            start_date = start_date or (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")

            data = self._obb.equity.price.historical(
                ticker,
                start_date=start_date,
                end_date=end_date,
                interval=interval,
            )
            df = data.to_dataframe()
            return self._standardize(df, ticker)
        except Exception as e:
            log.debug(f"OpenBB equity price history failed for {ticker}: {e}")
            return pd.DataFrame()

    def equity_fundamentals(self, ticker: str) -> Dict[str, Any]:
        """Get fundamental data for a ticker."""
        if not self._available:
            return {}

        try:
            data = self._obb.equity.fundamental.metrics(ticker)
            df = data.to_dataframe()
            if df.empty:
                return {}
            return df.iloc[-1].to_dict() if hasattr(df, "iloc") else {}
        except Exception as e:
            log.debug(f"OpenBB fundamentals failed for {ticker}: {e}")
            return {}

    def equity_screener(
        self,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 50,
    ) -> pd.DataFrame:
        """Screen equities by criteria."""
        if not self._available:
            return pd.DataFrame()
        try:
            data = self._obb.equity.screener(filters or {}, limit=limit)
            return data.to_dataframe()
        except Exception as e:
            log.debug(f"OpenBB screener failed: {e}")
            return pd.DataFrame()

    # ── Crypto ───────────────────────────────────────────

    def crypto_price_history(
        self,
        ticker: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        interval: str = "1d",
    ) -> pd.DataFrame:
        """Unified crypto price history."""
        if not self._available:
            return pd.DataFrame()

        try:
            end_date = end_date or datetime.now().strftime("%Y-%m-%d")
            start_date = start_date or (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")

            data = self._obb.crypto.price.historical(
                ticker,
                start_date=start_date,
                end_date=end_date,
                interval=interval,
            )
            df = data.to_dataframe()
            return self._standardize(df, ticker)
        except Exception as e:
            log.debug(f"OpenBB crypto price history failed for {ticker}: {e}")
            return pd.DataFrame()

    # ── Economic Data ─────────────────────────────────────

    def economic_indicator(
        self,
        indicator: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
    ) -> pd.DataFrame:
        """
        Fetch economic indicator data.

        Common indicators: GDP, CPI, UNEMPLOYMENT, FEDFUNDS, T10Y2Y
        """
        if not self._available:
            return pd.DataFrame()

        try:
            end_date = end_date or datetime.now().strftime("%Y-%m-%d")
            start_date = start_date or (datetime.now() - timedelta(days=3650)).strftime("%Y-%m-%d")

            data = self._obb.economy.gdp(indicator, start_date=start_date, end_date=end_date)
            return data.to_dataframe()
        except Exception:
            # Try different endpoint patterns
            try:
                data = self._obb.economy.indicator(
                    indicator,
                    start_date=start_date,
                    end_date=end_date,
                )
                return data.to_dataframe()
            except Exception as e:
                log.debug(f"OpenBB economic indicator failed for {indicator}: {e}")
                return pd.DataFrame()

    def economic_calendar(self) -> pd.DataFrame:
        """Get upcoming economic events calendar."""
        if not self._available:
            return pd.DataFrame()
        try:
            data = self._obb.economy.calendar()
            return data.to_dataframe()
        except Exception as e:
            log.debug(f"OpenBB economic calendar failed: {e}")
            return pd.DataFrame()

    # ── Options ──────────────────────────────────────────

    def options_chain(
        self,
        ticker: str,
        expiration: Optional[str] = None,
    ) -> pd.DataFrame:
        """Get options chain for a ticker."""
        if not self._available:
            return pd.DataFrame()
        try:
            data = self._obb.derivatives.options.chains(
                ticker,
                expiration=expiration or "",
            )
            return data.to_dataframe()
        except Exception as e:
            log.debug(f"OpenBB options chain failed for {ticker}: {e}")
            return pd.DataFrame()

    # ── News ─────────────────────────────────────────────

    def news(
        self,
        ticker: str,
        limit: int = 20,
        provider: str = "benzinga",
    ) -> List[Dict[str, Any]]:
        """Get news for a ticker."""
        if not self._available:
            return []
        try:
            data = self._obb.news.company(
                ticker,
                limit=limit,
                provider=provider,
            )
            df = data.to_dataframe()
            if df.empty:
                return []
            return df.to_dict("records")
        except Exception as e:
            log.debug(f"OpenBB news failed for {ticker}: {e}")
            return []

    # ── Utilities ────────────────────────────────────────

    def available_indicators(self) -> List[str]:
        """List available economic indicators."""
        if not self._available:
            return []
        try:
            data = self._obb.economy.indicators()
            df = data.to_dataframe()
            return df["symbol"].tolist() if "symbol" in df.columns else []
        except Exception:
            return ["GDP", "CPI", "UNEMPLOYMENT", "FEDFUNDS", "T10Y2Y", "T5YIE"]

    @staticmethod
    def _standardize(df: pd.DataFrame, ticker: str) -> pd.DataFrame:
        """
        Standardize OpenBB output to OmniTrader format.
        Ensures columns: open, high, low, close, volume
        """
        if df.empty:
            return df

        # Map OpenBB column names to standard
        column_map = {
            "o": "open", "h": "high", "l": "low", "c": "close",
            "v": "volume", "vw": "vwap",
        }
        df = df.rename(columns=column_map)

        # Ensure required columns exist
        for col in ["open", "high", "low", "close", "volume"]:
            if col not in df.columns:
                df[col] = 0.0

        # Standardize index to datetime
        if not isinstance(df.index, pd.DatetimeIndex):
            if "date" in df.columns:
                df["date"] = pd.to_datetime(df["date"])
                df = df.set_index("date")
            elif "timestamp" in df.columns:
                df["timestamp"] = pd.to_datetime(df["timestamp"])
                df = df.set_index("timestamp")

        return df[["open", "high", "low", "close", "volume"]]


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------

_singleton: Optional[OpenBBAdapter] = None


def get_openbb_adapter() -> OpenBBAdapter:
    """Get or create the singleton OpenBB adapter."""
    global _singleton
    if _singleton is None:
        _singleton = OpenBBAdapter()
    return _singleton
