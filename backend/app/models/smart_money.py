"""Smart Money ORM Models.

SQLAlchemy models for persisting liquidity levels, sweeps, Order Blocks,
Fair Value Gaps, Supply/Demand zones, Breaker Blocks, and Smart Money snapshots.
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class LiquidityLevelModel(Base):
    """Liquidity levels (EQH, EQL, BSL, SSL)."""

    __tablename__ = "liquidity_levels"
    __table_args__ = (
        Index("ix_liq_levels_symbol_tf", "symbol", "timeframe"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    type: Mapped[str] = mapped_column(String(16), nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    touch_count: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class LiquiditySweepModel(Base):
    """Liquidity sweep / stop hunt records."""

    __tablename__ = "liquidity_sweeps"
    __table_args__ = (
        Index("ix_liq_sweeps_symbol_tf_ts", "symbol", "timeframe", "timestamp"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    direction: Mapped[str] = mapped_column(String(32), nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    swept_level_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    confidence: Mapped[int] = mapped_column(Integer, nullable=False, default=90)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="Confirmed")


class OrderBlockModel(Base):
    """Order Block records."""

    __tablename__ = "order_blocks"
    __table_args__ = (
        Index("ix_ob_symbol_tf_ts", "symbol", "timeframe", "creation_timestamp"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    type: Mapped[str] = mapped_column(String(16), nullable=False)
    price_top: Mapped[float] = mapped_column(Float, nullable=False)
    price_bottom: Mapped[float] = mapped_column(Float, nullable=False)
    creation_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    freshness: Mapped[str] = mapped_column(String(32), nullable=False, default="Fresh")
    touch_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    score: Mapped[int] = mapped_column(Integer, nullable=False, default=85)


class FairValueGapModel(Base):
    """Fair Value Gap (FVG) records."""

    __tablename__ = "fair_value_gaps"
    __table_args__ = (
        Index("ix_fvg_symbol_tf_ts", "symbol", "timeframe", "creation_timestamp"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    type: Mapped[str] = mapped_column(String(16), nullable=False)
    top_price: Mapped[float] = mapped_column(Float, nullable=False)
    bottom_price: Mapped[float] = mapped_column(Float, nullable=False)
    gap_size: Mapped[float] = mapped_column(Float, nullable=False)
    creation_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="Open")
    fill_percentage: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)


class SupplyDemandZoneModel(Base):
    """Supply and Demand zone records."""

    __tablename__ = "supply_demand_zones"
    __table_args__ = (
        Index("ix_sd_symbol_tf_ts", "symbol", "timeframe", "creation_timestamp"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    zone_type: Mapped[str] = mapped_column(String(16), nullable=False)
    top_price: Mapped[float] = mapped_column(Float, nullable=False)
    bottom_price: Mapped[float] = mapped_column(Float, nullable=False)
    creation_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    freshness: Mapped[str] = mapped_column(String(32), nullable=False, default="Fresh")
    retest_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    strength_score: Mapped[int] = mapped_column(Integer, nullable=False, default=80)


class BreakerBlockModel(Base):
    """Breaker Block records."""

    __tablename__ = "breaker_blocks"
    __table_args__ = (
        Index("ix_breaker_symbol_tf_ts", "symbol", "timeframe", "timestamp"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    type: Mapped[str] = mapped_column(String(16), nullable=False)
    top_price: Mapped[float] = mapped_column(Float, nullable=False)
    bottom_price: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    mitigated: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class SmartMoneySnapshotModel(Base):
    """Overall Smart Money analysis snapshot per symbol/timeframe."""

    __tablename__ = "smart_money_snapshots"
    __table_args__ = (
        Index("ix_sm_snap_symbol_tf_ts", "symbol", "timeframe", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    premium_zone: Mapped[str] = mapped_column(String(32), nullable=False)
    premium_pct: Mapped[float] = mapped_column(Float, nullable=False)
    efficiency_score: Mapped[int] = mapped_column(Integer, nullable=False)
    efficiency_state: Mapped[str] = mapped_column(String(32), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
