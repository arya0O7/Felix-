"""OHLCV normalization, integrity checks, and freshness diagnostics."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from math import isfinite
from typing import Any, Dict, List, Optional

import pandas as pd

from omnitrader.core.exceptions import DataNormalizationError


REQUIRED_COLUMNS = ("open", "high", "low", "close", "volume")


@dataclass
class DataQualityDiagnostics:
    """Machine-readable quality and freshness result for one OHLCV response."""

    ticker: str = ""
    provider: str = ""
    checked_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    rows: int = 0
    latest_timestamp: Optional[datetime] = None
    timezone: Optional[str] = None
    freshness_seconds: Optional[float] = None
    stale: bool = False
    missing_values: int = 0
    duplicate_timestamps: int = 0
    non_monotonic_timestamps: bool = False
    invalid_ohlc_rows: int = 0
    negative_volume_rows: int = 0
    issues: List[str] = field(default_factory=list)
    quality_score: float = 0.0

    @property
    def is_valid(self) -> bool:
        return not self.issues

    def to_dict(self) -> Dict[str, Any]:
        result = asdict(self)
        for key in ("checked_at", "latest_timestamp"):
            if result[key] is not None:
                result[key] = result[key].isoformat()
        result["is_valid"] = self.is_valid
        return result


def normalize_ohlcv(frame: pd.DataFrame, ticker: str = "") -> pd.DataFrame:
    """Return a predictable OHLCV frame without mutating the provider result."""
    if not isinstance(frame, pd.DataFrame) or frame.empty:
        raise DataNormalizationError(f"No OHLCV data returned for {ticker or 'ticker'}")

    result = frame.copy()
    if isinstance(result.columns, pd.MultiIndex):
        # yfinance can return (field, ticker) columns for multi-symbol calls.
        result.columns = [str(column[0]) if column else "" for column in result.columns]
    result.columns = [str(column).strip().lower().replace(" ", "_") for column in result.columns]
    missing = [column for column in REQUIRED_COLUMNS if column not in result.columns]
    if missing:
        raise DataNormalizationError(
            f"OHLCV data for {ticker or 'ticker'} is missing columns: {', '.join(missing)}"
        )

    try:
        index = pd.to_datetime(result.index, errors="raise")
    except Exception as exc:
        raise DataNormalizationError(f"Invalid OHLCV timestamps for {ticker or 'ticker'}") from exc
    if not isinstance(index, pd.DatetimeIndex):
        index = pd.DatetimeIndex(index)
    if index.tz is None:
        index = index.tz_localize(timezone.utc)
    result.index = index

    for column in REQUIRED_COLUMNS:
        result[column] = pd.to_numeric(result[column], errors="coerce")
    return result


def _stale_after_seconds(interval: str) -> float:
    unit = interval[-1:].lower()
    try:
        amount = float(interval[:-1]) if unit in {"m", "h", "d", "w"} else 1.0
    except ValueError:
        amount = 1.0
    seconds = {"m": 60, "h": 3600, "d": 86400, "w": 604800}.get(unit, 86400)
    # A few bars of tolerance avoids flagging normal market closures as stale.
    return max(seconds * amount * 3, 86400 if unit == "d" else seconds * amount * 2)


def assess_ohlcv(
    frame: pd.DataFrame,
    ticker: str = "",
    provider: str = "",
    interval: str = "1d",
    stale_after_seconds: Optional[float] = None,
) -> DataQualityDiagnostics:
    """Inspect normalized OHLCV data and return diagnostics without changing it."""
    report = DataQualityDiagnostics(
        ticker=ticker,
        provider=provider,
        rows=len(frame),
        timezone=str(frame.index.tz) if isinstance(frame.index, pd.DatetimeIndex) else None,
    )
    if frame.empty:
        report.issues.append("empty_data")
        return report

    required = frame[list(REQUIRED_COLUMNS)]
    report.missing_values = int(required.isna().sum().sum())
    report.duplicate_timestamps = int(frame.index.duplicated(keep=False).sum())
    report.non_monotonic_timestamps = not frame.index.is_monotonic_increasing
    numeric = required.map(lambda value: isfinite(float(value)) if pd.notna(value) else False)
    report.invalid_ohlc_rows = int((~numeric.all(axis=1)).sum())
    report.negative_volume_rows = int((required["volume"] < 0).sum())

    valid_numeric = numeric.all(axis=1)
    valid_rows = required.loc[valid_numeric]
    if not valid_rows.empty:
        invalid_range = (
            (valid_rows["high"] < valid_rows[["open", "close"]].max(axis=1))
            | (valid_rows["low"] > valid_rows[["open", "close"]].min(axis=1))
            | (valid_rows["high"] < valid_rows["low"])
        )
        report.invalid_ohlc_rows += int(invalid_range.sum())

    latest = frame.index.max()
    if pd.notna(latest):
        report.latest_timestamp = latest.to_pydatetime()
        now = datetime.now(timezone.utc)
        latest_utc = report.latest_timestamp.astimezone(timezone.utc)
        report.freshness_seconds = max(0.0, (now - latest_utc).total_seconds())
        report.stale = report.freshness_seconds > (
            stale_after_seconds if stale_after_seconds is not None else _stale_after_seconds(interval)
        )

    if report.missing_values:
        report.issues.append("missing_values")
    if report.duplicate_timestamps:
        report.issues.append("duplicate_timestamps")
    if report.non_monotonic_timestamps:
        report.issues.append("non_monotonic_timestamps")
    if report.invalid_ohlc_rows:
        report.issues.append("invalid_ohlc_rows")
    if report.negative_volume_rows:
        report.issues.append("negative_volume")
    if report.stale:
        report.issues.append("stale_data")

    penalties = (
        min(report.missing_values / max(report.rows * len(REQUIRED_COLUMNS), 1), 1.0) * 0.35
        + min(report.invalid_ohlc_rows / max(report.rows, 1), 1.0) * 0.35
        + min(report.duplicate_timestamps / max(report.rows, 1), 1.0) * 0.15
        + (0.1 if report.non_monotonic_timestamps else 0.0)
        + (0.05 if report.stale else 0.0)
    )
    report.quality_score = round(max(0.0, min(1.0, 1.0 - penalties)), 4)
    return report


def validate_ohlcv(
    frame: pd.DataFrame,
    ticker: str = "",
    provider: str = "",
    interval: str = "1d",
    strict: bool = True,
) -> DataQualityDiagnostics:
    """Normalize, assess, and optionally reject structurally invalid data.

    Freshness is reported but is not rejected by default: weekends, holidays,
    and delayed feeds are legitimate states for a trading data consumer.
    """
    normalized = normalize_ohlcv(frame, ticker=ticker)
    report = assess_ohlcv(normalized, ticker=ticker, provider=provider, interval=interval)
    if strict and any(issue != "stale_data" for issue in report.issues):
        raise DataNormalizationError(
            f"OHLCV integrity check failed for {ticker or 'ticker'}: {', '.join(report.issues)}"
        )
    return report
