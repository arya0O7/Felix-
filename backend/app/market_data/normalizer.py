"""Data Normalizer — converts raw provider data to canonical schemas.

Architectural decision: The normalizer sits between the provider and the
rest of the system. It ensures that regardless of which provider supplies
the data, downstream code always receives clean, consistent Candle objects
with:
  - Consistent precision (rounded to symbol's digit count)
  - Normalized timestamps (always UTC)
  - Consistent volume handling (provider-specific volume types mapped)
  - Proper symbol name casing (always uppercase)

This is a pure function module — no state, no side effects — making it
trivially testable and safe to use anywhere in the pipeline.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone

from app.market_data.schemas import Candle, SymbolInfo

logger = logging.getLogger(__name__)


def normalize_candle(
    candle: Candle,
    digits: int = 5,
) -> Candle:
    """Normalize a single candle to canonical form.

    Args:
        candle: Raw candle from any provider.
        digits: Number of decimal places to round prices to.

    Returns:
        A new Candle with normalized values.
    """
    rounded_digits = min(digits, 10)

    return Candle(
        symbol=candle.symbol.upper(),
        timeframe=candle.timeframe.upper(),
        timestamp=_normalize_timestamp(candle.timestamp),
        open=round(candle.open, rounded_digits),
        high=round(candle.high, rounded_digits),
        low=round(candle.low, rounded_digits),
        close=round(candle.close, rounded_digits),
        volume=max(0.0, round(candle.volume, 4)),
        provider=candle.provider.lower(),
    )


def normalize_candles(
    candles: list[Candle],
    digits: int = 5,
) -> list[Candle]:
    """Normalize a batch of candles.

    Returns candles sorted by timestamp ascending.
    """
    normalized = [normalize_candle(c, digits) for c in candles]
    normalized.sort(key=lambda c: c.timestamp)
    return normalized


def normalize_symbol_info(raw: SymbolInfo) -> SymbolInfo:
    """Normalize symbol metadata to canonical form.

    Ensures consistent casing, precision, and value ranges.
    """
    return SymbolInfo(
        name=raw.name.upper(),
        description=raw.description.strip(),
        category=raw.category.strip().title(),
        exchange=raw.exchange.strip().upper(),
        digits=max(0, min(raw.digits, 10)),
        point=max(0.0000000001, raw.point),
        contract_size=max(0.01, raw.contract_size),
        min_volume=max(0.001, raw.min_volume),
        max_volume=max(raw.min_volume, raw.max_volume),
        volume_step=max(0.001, raw.volume_step),
        spread=max(0.0, raw.spread),
        time_open=raw.time_open,
        time_close=raw.time_close,
    )


def _normalize_timestamp(ts: datetime) -> datetime:
    """Ensure timestamp is always UTC-aware.

    If the timestamp is naive (no timezone info), it is assumed to be UTC
    and timezone info is attached. This handles inconsistent provider
    behavior around timezone awareness.
    """
    if ts.tzinfo is None:
        return ts.replace(tzinfo=timezone.utc)
    return ts.astimezone(timezone.utc)
