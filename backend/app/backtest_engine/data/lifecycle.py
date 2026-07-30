"""Instrument Lifecycle and Contract Roll Manager for Hermes X Backtester."""

from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, Field
from app.backtest_engine.clock import ReadOnlyClock


class InstrumentMetaData(BaseModel):
    """Point-in-time instrument metadata."""

    model_config = ConfigDict(frozen=True)

    symbol: str = Field(..., min_length=1, max_length=32)
    asset_class: str = Field(..., description="e.g. FOREX, CRYPTO, COMMODITY, INDEX, FUTURES")
    listed_date: datetime = Field(..., description="Date instrument became active/tradable")
    delisted_date: datetime | None = Field(default=None, description="Date instrument delisted/expired")
    contract_expiry: datetime | None = Field(default=None, description="Futures/options expiration timestamp")


class InstrumentLifecycleManager:
    """Tracks point-in-time active tradable universe and contract rolls to prevent survivorship bias."""

    def __init__(self, instruments: list[InstrumentMetaData]) -> None:
        self._instruments = instruments

    def get_active_universe(self, clock: ReadOnlyClock) -> list[str]:
        """Returns list of active tradable symbols as-of clock.now."""
        now = clock.now
        active = []
        for inst in self._instruments:
            if inst.listed_date <= now:
                if inst.delisted_date is not None and now >= inst.delisted_date:
                    continue
                if inst.contract_expiry is not None and now >= inst.contract_expiry:
                    continue
                active.append(inst.symbol)
        return active
