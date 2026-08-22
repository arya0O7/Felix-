"""Market Structure ORM Models.

SQLAlchemy models for storing swings, Break of Structure (BOS),
Change of Character (CHoCH), and structure analysis snapshots.
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class SwingModel(Base):
    """Detected swing highs and lows."""

    __tablename__ = "swings"
    __table_args__ = (
        Index("ix_swings_symbol_tf_ts", "symbol", "timeframe", "timestamp"),
        Index("ix_swings_symbol_tf_type", "symbol", "timeframe", "swing_type"),
    )

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    swing_type: Mapped[str] = mapped_column(String(8), nullable=False)  # HIGH or LOW
    level: Mapped[str] = mapped_column(
        String(8), nullable=False, default="MAJOR"
    )  # MAJOR or MINOR
    price: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    index_val: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )


class BOSModel(Base):
    """Break of Structure (BOS) records."""

    __tablename__ = "bos_events"
    __table_args__ = (
        Index("ix_bos_symbol_tf_ts", "symbol", "timeframe", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    price: Mapped[float] = mapped_column(Float, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    broken_swing_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )


class CHoCHModel(Base):
    """Change of Character (CHoCH) structural reversal records."""

    __tablename__ = "choch_events"
    __table_args__ = (
        Index("ix_choch_symbol_tf_ts", "symbol", "timeframe", "confirmation_timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    previous_trend: Mapped[str] = mapped_column(String(32), nullable=False)
    new_trend: Mapped[str] = mapped_column(String(32), nullable=False)
    confirmation_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    broken_swing_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )


class StructureSnapshotModel(Base):
    """Persisted market structure snapshot per symbol and timeframe."""

    __tablename__ = "structure_snapshots"
    __table_args__ = (
        Index("ix_struct_symbol_tf_ts", "symbol", "timeframe", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    trend: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence: Mapped[int] = mapped_column(Integer, nullable=False)
    hh: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    hl: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    lh: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    ll: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    bos_detected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    bos_direction: Mapped[str | None] = mapped_column(String(16), nullable=True)
    bos_price: Mapped[float | None] = mapped_column(Float, nullable=True)
    choch_detected: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    latest_swing_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    latest_swing_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
