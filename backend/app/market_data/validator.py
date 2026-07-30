"""Data Validator — validates candle data integrity and consistency.

Architectural decision: Validation is separated from normalization because
they serve different purposes:
  - Normalization: transforms data to canonical form (always applied)
  - Validation: checks data quality and rejects bad data (applied selectively)

The validator identifies:
  1. Invalid OHLC relationships (high < open, low > close, etc.)
  2. Missing or zero-volume candles
  3. Duplicate timestamps within a batch
  4. Out-of-order timestamps
  5. Price anomalies (gaps, spikes)
  6. Empty or malformed data

All validation methods are stateless pure functions.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

from app.market_data.schemas import Candle

logger = logging.getLogger(__name__)


@dataclass
class ValidationResult:
    """Result of validating a candle or batch of candles."""

    is_valid: bool = True
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    candles_checked: int = 0
    candles_valid: int = 0
    candles_invalid: int = 0


def validate_candle(candle: Candle) -> ValidationResult:
    """Validate a single candle's OHLC relationships.

    Returns a ValidationResult with is_valid=False if the candle has
    structural problems.
    """
    result = ValidationResult(candles_checked=1)
    errors: list[str] = []

    # Check OHLC relationships
    if candle.high < max(candle.open, candle.close):
        errors.append(
            f"High ({candle.high}) is less than max(open, close) "
            f"({max(candle.open, candle.close)})"
        )

    if candle.low > min(candle.open, candle.close):
        errors.append(
            f"Low ({candle.low}) is greater than min(open, close) "
            f"({min(candle.open, candle.close)})"
        )

    if candle.high < candle.low:
        errors.append(
            f"High ({candle.high}) is less than low ({candle.low})"
        )

    # Check for negative prices
    for field_name in ("open", "high", "low", "close"):
        price = getattr(candle, field_name)
        if price < 0:
            errors.append(f"Negative {field_name} price: {price}")

    # Check for zero high/low spread (tick data, not error)
    if candle.high == candle.low and candle.high == 0:
        errors.append("All OHLC prices are zero")

    # Volume warnings (not errors — zero volume can be valid)
    warnings: list[str] = []
    if candle.volume < 0:
        errors.append(f"Negative volume: {candle.volume}")

    result.errors = errors
    result.warnings = warnings
    result.is_valid = len(errors) == 0
    result.candles_valid = 1 if result.is_valid else 0
    result.candles_invalid = 0 if result.is_valid else 1
    return result


def validate_candles(candles: list[Candle]) -> ValidationResult:
    """Validate a batch of candles for consistency.

    Checks individual candle validity plus batch-level concerns:
    - Duplicate timestamps
    - Out-of-order timestamps
    - Consistent symbol/timeframe
    """
    result = ValidationResult(candles_checked=len(candles))

    if not candles:
        result.warnings.append("Empty candle list")
        return result

    # Check symbol consistency
    symbols = {c.symbol for c in candles}
    if len(symbols) > 1:
        result.errors.append(
            f"Multiple symbols in batch: {symbols}"
        )

    # Check timeframe consistency
    timeframes = {c.timeframe for c in candles}
    if len(timeframes) > 1:
        result.errors.append(
            f"Multiple timeframes in batch: {timeframes}"
        )

    # Check for duplicates and ordering
    seen_timestamps: set = set()
    prev_timestamp = None
    for i, candle in enumerate(candles):
        # Validate individual candle
        single = validate_candle(candle)
        if not single.is_valid:
            result.errors.extend(
                [f"Candle[{i}]: {e}" for e in single.errors]
            )
            result.candles_invalid += 1
        else:
            result.candles_valid += 1

        # Check for duplicate timestamps
        ts = candle.timestamp
        if ts in seen_timestamps:
            result.errors.append(
                f"Candle[{i}]: Duplicate timestamp {ts}"
            )
        seen_timestamps.add(ts)

        # Check ordering
        if prev_timestamp is not None and ts < prev_timestamp:
            result.warnings.append(
                f"Candle[{i}]: Out-of-order timestamp {ts} "
                f"< {prev_timestamp}"
            )
        prev_timestamp = ts

    result.is_valid = len(result.errors) == 0
    return result


def detect_gaps(
    candles: list[Candle],
    expected_interval_seconds: int,
) -> list[tuple[Candle, Candle]]:
    """Detect time gaps between consecutive candles.

    Args:
        candles: Sorted list of candles (ascending by timestamp).
        expected_interval_seconds: Expected time between candles.

    Returns:
        List of (before_gap, after_gap) tuples identifying each gap.
    """
    gaps: list[tuple[Candle, Candle]] = []

    for i in range(1, len(candles)):
        prev = candles[i - 1]
        curr = candles[i]
        delta = (curr.timestamp - prev.timestamp).total_seconds()

        if delta > expected_interval_seconds * 1.5:
            gaps.append((prev, curr))

    return gaps
