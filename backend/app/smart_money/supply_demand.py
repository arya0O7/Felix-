"""Supply & Demand Detector — Zone Identification & Retest Tracking.

Identifies institutional Supply and Demand zones and tracks retest count and strength.
"""

from __future__ import annotations

from typing import Sequence

from app.shared.contracts.candle import Candle
from app.shared.contracts.smart_money import SupplyDemandZone


class SupplyDemandDetector:
    """Detects Supply and Demand zones and tracks retests."""

    def detect_zones(self, candles: Sequence[Candle]) -> list[SupplyDemandZone]:
        """Detect Supply and Demand zones from strong price departures."""
        if len(candles) < 3:
            return []

        zones: list[SupplyDemandZone] = []

        for i in range(1, len(candles) - 1):
            curr = candles[i]
            nxt = candles[i + 1]

            range_curr = curr.high - curr.low
            body_nxt = abs(nxt.close - nxt.open)

            # Demand Zone: Consolidation or small body followed by strong rally
            if nxt.close > nxt.open and body_nxt > range_curr * 1.5:
                zone_id = (
                    f"sd:demand:{curr.symbol}:{curr.timeframe}:"
                    f"{curr.timestamp.isoformat()}"
                )
                zones.append(
                    SupplyDemandZone(
                        id=zone_id,
                        symbol=curr.symbol,
                        timeframe=curr.timeframe,
                        zone_type="Demand",
                        top_price=curr.high,
                        bottom_price=curr.low,
                        creation_timestamp=curr.timestamp,
                        freshness="Fresh",
                        retest_count=0,
                        strength_score=85,
                    )
                )

            # Supply Zone: Consolidation or small body followed by strong drop
            elif nxt.close < nxt.open and body_nxt > range_curr * 1.5:
                zone_id = (
                    f"sd:supply:{curr.symbol}:{curr.timeframe}:"
                    f"{curr.timestamp.isoformat()}"
                )
                zones.append(
                    SupplyDemandZone(
                        id=zone_id,
                        symbol=curr.symbol,
                        timeframe=curr.timeframe,
                        zone_type="Supply",
                        top_price=curr.high,
                        bottom_price=curr.low,
                        creation_timestamp=curr.timestamp,
                        freshness="Fresh",
                        retest_count=0,
                        strength_score=85,
                    )
                )

        # Track retests
        updated_zones: list[SupplyDemandZone] = []
        for zone in zones:
            subsequent = [
                c for c in candles if c.timestamp > zone.creation_timestamp
            ]
            if len(subsequent) > 1:
                subsequent = subsequent[1:]
            else:
                subsequent = []

            retests = 0
            for c in subsequent:
                if (
                    zone.zone_type == "Demand"
                    and c.low <= zone.top_price
                    and c.high >= zone.bottom_price
                ):
                    retests += 1
                elif (
                    zone.zone_type == "Supply"
                    and c.high >= zone.bottom_price
                    and c.low <= zone.top_price
                ):
                    retests += 1

            freshness = "Fresh"
            if retests >= 3:
                freshness = "Exhausted"
            elif retests >= 1:
                freshness = "Retested"

            score = max(20, zone.strength_score - (retests * 15))
            updated_zones.append(
                SupplyDemandZone(
                    id=zone.id,
                    symbol=zone.symbol,
                    timeframe=zone.timeframe,
                    zone_type=zone.zone_type,
                    top_price=zone.top_price,
                    bottom_price=zone.bottom_price,
                    creation_timestamp=zone.creation_timestamp,
                    freshness=freshness,  # type: ignore[arg-type]
                    retest_count=retests,
                    strength_score=score,
                )
            )

        return updated_zones
