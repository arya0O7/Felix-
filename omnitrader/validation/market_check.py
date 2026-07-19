"""
Point-in-time market validation.

Ensures data freshness, spread quality, and liquidity before execution.
Rejects or defers trades when market conditions are unreliable.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional

from omnitrader.core.logging import get_logger
from omnitrader.schemas.models import DataMetadata, MarketSnapshot, TradeDecision

log = get_logger(__name__, component="market_validation")


class ValidationResult:
    """Outcome of a market validation check."""

    def __init__(self):
        self.passed = True
        self.checks: List[Dict[str, Any]] = []
        self.warnings: List[str] = []
        self.rejections: List[str] = []

    def add_check(self, name: str, passed: bool, message: str, severity: str = "warning"):
        self.checks.append({
            "name": name,
            "passed": passed,
            "message": message,
            "severity": severity,
        })
        if not passed:
            if severity == "critical":
                self.rejections.append(message)
                self.passed = False
            else:
                self.warnings.append(message)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed,
            "checks": self.checks,
            "warnings": self.warnings,
            "rejections": self.rejections,
            "check_count": len(self.checks),
            "passed_count": sum(1 for c in self.checks if c["passed"]),
        }


class MarketValidator:
    """
    Point-in-time validation before trade execution.

    Checks:
      1. Data freshness — how old is the last price?
      2. Spread quality — is the bid-ask spread reasonable?
      3. Volume check — is there enough liquidity?
      4. Price sanity — does the price make sense?
      5. Market hours — is the market open?
      6. Data metadata quality score
    """

    def __init__(
        self,
        max_data_age_seconds: int = 300,
        max_spread_pct: float = 0.02,
        min_volume: float = 10_000,
        min_quality_score: float = 0.5,
        require_market_hours: bool = True,
    ):
        self.max_data_age_seconds = max_data_age_seconds
        self.max_spread_pct = max_spread_pct
        self.min_volume = min_volume
        self.min_quality_score = min_quality_score
        self.require_market_hours = require_market_hours

    def validate(
        self,
        snapshot: MarketSnapshot,
        decision: TradeDecision,
        metadata: Optional[DataMetadata] = None,
        bid: Optional[float] = None,
        ask: Optional[float] = None,
    ) -> ValidationResult:
        """
        Run all validation checks on the market data + proposed trade.

        Returns ValidationResult with pass/fail and detailed check list.
        """
        result = ValidationResult()

        # 1. Data freshness
        self._check_freshness(result, snapshot, metadata)

        # 2. Price sanity
        self._check_price_sanity(result, snapshot)

        # 3. Volume check
        self._check_volume(result, snapshot)

        # 4. Spread quality (if bid/ask provided)
        if bid is not None and ask is not None:
            self._check_spread(result, bid, ask, snapshot)

        # 5. Data metadata quality
        if metadata:
            self._check_metadata_quality(result, metadata)

        # 6. Market hours (basic check)
        self._check_market_hours(result, snapshot)

        status = "PASSED" if result.passed else "REJECTED"
        log.info(
            f"Market validation {status} for {decision.ticker}: "
            f"{result.checks_passed}/{result.checks_total} checks",
            extra={
                "ticker": decision.ticker,
                "status": status,
                "rejections": result.rejections,
            },
        )

        return result

    def _check_freshness(
        self, result: ValidationResult, snapshot: MarketSnapshot, metadata: Optional[DataMetadata]
    ):
        """Check if data is recent enough."""
        fetch_time = snapshot.fetched_at
        if metadata and metadata.latest_timestamp:
            fetch_time = metadata.latest_timestamp

        age = (datetime.now(timezone.utc) - fetch_time).total_seconds()

        if age > self.max_data_age_seconds * 3:
            result.add_check(
                "data_freshness", False,
                f"Data is {age:.0f}s old (>{self.max_data_age_seconds * 3}s) — STALE",
                severity="critical",
            )
        elif age > self.max_data_age_seconds:
            result.add_check(
                "data_freshness", False,
                f"Data is {age:.0f}s old (>{self.max_data_age_seconds}s) — borderline",
                severity="warning",
            )
        else:
            result.add_check(
                "data_freshness", True,
                f"Data is {age:.0f}s old — fresh",
            )

    def _check_price_sanity(self, result: ValidationResult, snapshot: MarketSnapshot):
        """Basic price sanity checks."""
        price = snapshot.current_price

        if price <= 0:
            result.add_check(
                "price_sanity", False,
                f"Price is ${price} — invalid (must be > 0)",
                severity="critical",
            )
            return

        # Check for extreme single-day moves (> 50%)
        if abs(snapshot.day_change_pct) > 0.50:
            result.add_check(
                "price_sanity", False,
                f"Day change {snapshot.day_change_pct:.1%} is extreme — verify price",
                severity="warning",
            )
        else:
            result.add_check("price_sanity", True, "Price within normal range")

        # Check 52-week range
        if snapshot.high_52w and snapshot.low_52w:
            if price > snapshot.high_52w * 1.1:
                result.add_check(
                    "price_sanity", False,
                    f"Price ${price} is above 52w high ${snapshot.high_52w}",
                    severity="warning",
                )
            elif price < snapshot.low_52w * 0.9:
                result.add_check(
                    "price_sanity", False,
                    f"Price ${price} is below 52w low ${snapshot.low_52w}",
                    severity="warning",
                )
            else:
                result.add_check("price_sanity", True, "Price within 52w range")

    def _check_volume(self, result: ValidationResult, snapshot: MarketSnapshot):
        """Check if volume is sufficient for execution."""
        vol = snapshot.volume
        avg_vol = snapshot.avg_volume_20d

        if vol < self.min_volume:
            result.add_check(
                "volume", False,
                f"Volume {vol:,.0f} below minimum {self.min_volume:,.0f}",
                severity="warning",
            )
        elif avg_vol > 0 and vol < avg_vol * 0.1:
            result.add_check(
                "volume", False,
                f"Volume {vol:,.0f} is {vol/avg_vol:.1%} of 20d avg — unusually low",
                severity="warning",
            )
        else:
            result.add_check("volume", True, f"Volume {vol:,.0f} is adequate")

    def _check_spread(
        self, result: ValidationResult, bid: float, ask: float, snapshot: MarketSnapshot
    ):
        """Check bid-ask spread quality."""
        if bid <= 0 or ask <= 0 or ask <= bid:
            result.add_check(
                "spread", False,
                f"Invalid bid/ask: bid={bid}, ask={ask}",
                severity="critical",
            )
            return

        spread = ask - bid
        mid = (bid + ask) / 2
        spread_pct = spread / mid if mid > 0 else 0

        if spread_pct > self.max_spread_pct:
            result.add_check(
                "spread", False,
                f"Spread {spread_pct:.2%} exceeds max {self.max_spread_pct:.2%} (${spread:.2f})",
                severity="warning",
            )
        else:
            result.add_check(
                "spread", True,
                f"Spread {spread_pct:.2%} (${spread:.2f}) — acceptable",
            )

    def _check_metadata_quality(self, result: ValidationResult, metadata: DataMetadata):
        """Check data provider quality score."""
        score = metadata.quality_score
        if score < self.min_quality_score:
            result.add_check(
                "data_quality", False,
                f"Quality score {score:.2f} below minimum {self.min_quality_score:.2f} "
                f"(provider: {metadata.provider})",
                severity="warning",
            )
        else:
            result.add_check(
                "data_quality", True,
                f"Quality score {score:.2f} from {metadata.provider}",
            )

        if metadata.stale:
            result.add_check(
                "data_staleness", False,
                "Data flagged as stale by provider",
                severity="critical",
            )

    def _check_market_hours(self, result: ValidationResult, snapshot: MarketSnapshot):
        """Basic market hours check (US equities)."""
        if not self.require_market_hours:
            result.add_check("market_hours", True, "Market hours check disabled")
            return

        now = datetime.now(timezone.utc)
        hour = now.hour
        weekday = now.weekday()

        # Weekend check
        if weekday >= 5:
            result.add_check(
                "market_hours", False,
                f"Market closed — weekend (day={weekday})",
                severity="warning",
            )
            return

        # US market hours: 9:30-16:00 ET = 13:30-20:00 UTC
        # Simplified: check if within trading hours
        if 13 <= hour < 20:
            result.add_check("market_hours", True, "Market is open (US regular hours)")
        elif hour < 13:
            result.add_check(
                "market_hours", False,
                f"Market not yet open (hour={hour} UTC)",
                severity="warning",
            )
        else:
            result.add_check(
                "market_hours", False,
                f"Market closed (hour={hour} UTC, after-hours)",
                severity="warning",
            )
