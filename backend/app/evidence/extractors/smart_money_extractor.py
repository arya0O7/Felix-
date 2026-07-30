"""Smart Money Evidence Extractor.

Extracts normalized EvidenceItem objects from SmartMoneyResponse.
"""

from __future__ import annotations

import hashlib

from app.shared.contracts.evidence import EvidenceItem
from app.shared.contracts.smart_money import SmartMoneyResponse


class SmartMoneyEvidenceExtractor:
    """Extracts smart money evidence items."""

    def extract_evidence(self, sm: SmartMoneyResponse) -> list[EvidenceItem]:
        """Extract evidence items from SmartMoneyResponse."""
        items: list[EvidenceItem] = []
        sym = sm.symbol
        tf = sm.timeframe
        ts = sm.timestamp

        # 1. Fresh Order Blocks
        for ob in sm.order_blocks:
            if ob.freshness in ("Fresh", "Tested"):
                ev_id = hashlib.md5(f"sm:ob:{ob.id}".encode()).hexdigest()
                items.append(
                    EvidenceItem(
                        id=ev_id,
                        category="SmartMoney",
                        name=f"Fresh {ob.type} Order Block",
                        direction=ob.type,
                        strength=ob.score,
                        confidence=88,
                        weight=0.30,
                        reason=(
                            f"{ob.freshness} {ob.type.lower()} order block "
                            f"between {ob.price_bottom} and {ob.price_top}."
                        ),
                        timestamp=ob.creation_timestamp,
                        timeframe=tf,
                    )
                )

        # 2. Fair Value Gaps
        for fvg in sm.fair_value_gaps:
            if fvg.status in ("Open", "Partially Filled"):
                ev_id = hashlib.md5(f"sm:fvg:{fvg.id}".encode()).hexdigest()
                items.append(
                    EvidenceItem(
                        id=ev_id,
                        category="SmartMoney",
                        name=f"{fvg.type} Fair Value Gap ({fvg.status})",
                        direction=fvg.type,
                        strength=80,
                        confidence=85,
                        weight=0.30,
                        reason=(
                            f"{fvg.type} FVG ({fvg.gap_size:.2f} range) currently "
                            f"{fvg.fill_percentage:.1f}% filled."
                        ),
                        timestamp=fvg.creation_timestamp,
                        timeframe=tf,
                    )
                )

        # 3. Supply & Demand Zones
        for sd in sm.supply_demand:
            if sd.freshness != "Exhausted":
                direction = "Bearish" if sd.zone_type == "Supply" else "Bullish"
                ev_id = hashlib.md5(f"sm:sd:{sd.id}".encode()).hexdigest()
                items.append(
                    EvidenceItem(
                        id=ev_id,
                        category="SmartMoney",
                        name=f"Institutional {sd.zone_type} Zone ({sd.freshness})",
                        direction=direction,
                        strength=sd.strength_score,
                        confidence=85,
                        weight=0.30,
                        reason=(
                            f"{sd.freshness} institutional {sd.zone_type.lower()} "
                            f"zone from {sd.bottom_price} to {sd.top_price}."
                        ),
                        timestamp=sd.creation_timestamp,
                        timeframe=tf,
                    )
                )

        # 4. Premium / Discount Location
        pd_zone = sm.premium_discount
        if pd_zone.zone in ("Discount", "Premium"):
            direction = "Bullish" if pd_zone.zone == "Discount" else "Bearish"
            ev_id = hashlib.md5(
                f"sm:pd:{sym}:{tf}:{ts.isoformat()}".encode()
            ).hexdigest()
            items.append(
                EvidenceItem(
                    id=ev_id,
                    category="SmartMoney",
                    name=f"{pd_zone.zone} Zone Dealing Location",
                    direction=direction,
                    strength=78,
                    confidence=82,
                    weight=0.30,
                    reason=(
                        f"Price is operating inside {pd_zone.zone} zone "
                        f"({pd_zone.percentage:.1f}% relative depth)."
                    ),
                    timestamp=ts,
                    timeframe=tf,
                )
            )

        # 5. Liquidity Sweep
        latest_sweep = sm.liquidity.get("latest_sweep")
        if latest_sweep:
            direction = (
                "Bullish" if "Sell-side" in latest_sweep["direction"] else "Bearish"
            )
            ev_id = hashlib.md5(
                f"sm:sweep:{latest_sweep['id']}".encode()
            ).hexdigest()
            items.append(
                EvidenceItem(
                    id=ev_id,
                    category="SmartMoney",
                    name=f"Liquidity Sweep ({latest_sweep['direction']})",
                    direction=direction,
                    strength=92,
                    confidence=latest_sweep.get("confidence", 90),
                    weight=0.30,
                    reason=(
                        f"Confirmed {latest_sweep['direction']} sweep "
                        f"at price {latest_sweep['price']}."
                    ),
                    timestamp=ts,
                    timeframe=tf,
                )
            )

        return items
