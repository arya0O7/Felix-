from datetime import datetime, timezone

import pandas as pd
import pytest

from omnitrader.core.exceptions import DataNormalizationError
from omnitrader.data.cache import DataCache
from omnitrader.data.providers import ProviderRegistry, YFinanceProvider
from omnitrader.data.quality import assess_ohlcv, normalize_ohlcv, validate_ohlcv


def make_frame(index=None):
    if index is None:
        end = pd.Timestamp.now(tz="America/New_York").normalize()
        index = pd.date_range(end - pd.Timedelta(days=1), periods=2, tz="America/New_York")
    return pd.DataFrame(
        {
            "Open": [10.0, 11.0],
            "High": [12.0, 13.0],
            "Low": [9.0, 10.0],
            "Close": [11.0, 12.0],
            "Volume": [100.0, 120.0],
        },
        index=index,
    )


def test_normalize_and_assess_preserves_timezone_and_scores_valid_data():
    frame = normalize_ohlcv(make_frame(), ticker="TEST")

    report = assess_ohlcv(frame, ticker="TEST", provider="fixture", interval="1d")

    assert list(frame.columns[:5]) == ["open", "high", "low", "close", "volume"]
    assert report.timezone == "America/New_York"
    assert report.quality_score == 1.0
    assert report.is_valid


def test_integrity_check_rejects_invalid_ranges_and_negative_volume():
    frame = make_frame()
    frame.loc[frame.index[0], "High"] = 8
    frame.loc[frame.index[1], "Volume"] = -1

    with pytest.raises(DataNormalizationError, match="invalid_ohlc_rows"):
        validate_ohlcv(frame, ticker="TEST")


def test_freshness_is_diagnostic_not_a_structural_failure():
    old = pd.date_range("2020-01-01", periods=2, tz=timezone.utc)
    report = validate_ohlcv(make_frame(index=old), ticker="TEST")

    assert report.stale
    assert "stale_data" in report.issues
    assert report.is_valid is False


def test_registry_keeps_provider_order_and_thread_safe_cache_contract():
    first = object()
    second = object()
    registry = ProviderRegistry()
    registry.register(first, name="first")
    registry.register(second, name="second")
    cache = DataCache(ttl_seconds=60)
    cache.set("key", first)

    assert registry.names() == ["first", "second"]
    assert registry.candidates("second", "first")[0] == ("second", second)
    assert cache.get("key") is first


def test_yfinance_provider_supports_injected_fetcher_without_network_access():
    calls = []

    def fetcher(ticker, period, interval):
        calls.append((ticker, period, interval))
        return make_frame()

    provider = YFinanceProvider(fetcher=fetcher)
    result = provider.get_ohlcv("TEST", period="1mo", interval="1d")

    assert len(result) == 2
    assert calls == [("TEST", "1mo", "1d")]
