"""Timeframe Aggregator — builds higher-timeframe candles from lower ones.

Architectural decision: Aggregation is performed in-memory from the finest
available timeframe. For example, H4 candles are built by grouping M15 candles
in sets of 16. This ensures:
  1. Aggregated data is always consistent with source data
  2. No separate storage needed for each aggregation level
  3. Aggregation can be done on-the-fly from cached data

The aggregator only handles valid aggregation paths (M1->M5, M5->M15, etc.).
Invalid paths (e.g., M30->H4) are rejected with a ValueError.
"""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from app.market_data.schemas import Candle

logger = logging.getLogger(__name__)

# Aggregation ratios: how many source candles fit into one target candle
AGGREGATION_MAP: dict[tuple[str, str], int] = {
    ("M1", "M5"): 5,
    ("M5", "M15"): 3,
    ("M15", "M30"): 2,
    ("M30", "H1"): 2,
    ("M1", "H1"): 60,
    ("M1", "H4"): 360,
    ("M1", "D1"): 1440,
    ("M5", "H1"): 12,
    ("M5", "H4"): 72,
    ("M5", "D1"): 288,
    ("M15", "H1"): 4,
    ("M15", "H4"): 24,
    ("M15", "D1"): 96,
    ("H1", "H4"): 4,
    ("H1", "D1"): 24,
    ("H1", "W1"): 120,
    ("H1", "MN1"): 720,
    ("H4", "D1"): 6,
    ("H4", "W1"): 30,
    ("H4", "MN1"): 180,
    ("D1", "W1"): 5,
    ("D1", "MN1"): 30,
    ("W1", "MN1"): 4,
}


def can_aggregate(source_tf: str, target_tf: str) -> bool:
    """Check if source timeframe can be aggregated into target."""
    return (source_tf, target_tf) in AGGREGATION_MAP


def get_aggregation_ratio(source_tf: str, target_tf: str) -> int:
    """Get the number of source candles needed for one target candle.

    Raises:
        ValueError: If the aggregation path is not supported.
    """
    ratio = AGGREGATION_MAP.get((source_tf, target_tf))
    if ratio is None:
        msg = f"Cannot aggregate from {source_tf} to {target_tf}"
        raise ValueError(msg)
    return ratio


def aggregate_candles(
    candles: list[Candle],
    target_timeframe: str,
) -> list[Candle]:
    """Aggregate lower-timeframe candles into higher-timeframe candles.

    Args:
        candles: Source candles sorted by timestamp ascending. All must
                 share the same symbol and be from a single lower timeframe.
        target_timeframe: The desired output timeframe (e.g., "H4").

    Returns:
        List of aggregated candles in the target timeframe.

    Raises:
        ValueError: If aggregation path is not supported or candles are empty.
    """
    if not candles:
        return []

    source_tf = candles[0].timeframe
    symbol = candles[0].symbol
    provider = candles[0].provider

    ratio = get_aggregation_ratio(source_tf, target_timeframe)

    aggregated: list[Candle] = []
    chunk: list[Candle] = []

    for candle in candles:
        chunk.append(candle)
        if len(chunk) == ratio:
            agg = _merge_chunk(
                chunk, symbol, target_timeframe, provider
            )
            aggregated.append(agg)
            chunk = []

    # Handle remaining candles that don't form a complete group
    if chunk:
        logger.warning(
            "Incomplete aggregation chunk: %d %s candles "
            "(need %d for one %s)",
            len(chunk),
            source_tf,
            ratio,
            target_timeframe,
        )

    return aggregated


def _merge_chunk(
    candles: list[Candle],
    symbol: str,
    target_timeframe: str,
    provider: str,
) -> Candle:
    """Merge a group of source candles into one target candle.

    The merged candle uses:
    - First candle's open price
    - Maximum high across all candles
    - Minimum low across all candles
    - Last candle's close price
    - Sum of volumes
    - First candle's timestamp as the candle start
    """
    if not candles:
        msg = "Cannot merge empty candle list"
        raise ValueError(msg)

    return Candle(
        symbol=symbol,
        timeframe=target_timeframe,
        timestamp=candles[0].timestamp,
        open=candles[0].open,
        high=max(c.high for c in candles),
        low=min(c.low for c in candles),
        close=candles[-1].close,
        volume=sum(c.volume for c in candles),
        provider=provider,
    )
