"""Market Context ORM Models.

SQLAlchemy models for persisting regime history, session history, volatility metrics,
trend quality, and Market Context analysis snapshots.
"""

from datetime import datetime

from sqlalchemy import Boolean, DateTime, Float, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class RegimeHistoryModel(Base):
    """Market Regime history records."""

    __tablename__ = "regime_history"
    __table_args__ = (
        Index("ix_regime_symbol_tf_ts", "symbol", "timeframe", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    regime: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )


class SessionHistoryModel(Base):
    """Trading Session history records."""

    __tablename__ = "session_history"
    __table_args__ = (
        Index("ix_session_symbol_tf_ts", "symbol", "timeframe", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    session: Mapped[str] = mapped_column(String(32), nullable=False)
    expected_liquidity: Mapped[str] = mapped_column(String(16), nullable=False)
    is_overlap: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class VolatilityMetricsModel(Base):
    """Volatility measurements and regime records."""

    __tablename__ = "volatility_metrics"
    __table_args__ = (
        Index("ix_volatility_symbol_tf_ts", "symbol", "timeframe", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    score: Mapped[int] = mapped_column(Integer, nullable=False)
    regime: Mapped[str] = mapped_column(String(16), nullable=False)
    atr_percentile: Mapped[float] = mapped_column(Float, nullable=False)
    is_expanding: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class MarketContextSnapshotModel(Base):
    """Market Context analysis composite snapshot records."""

    __tablename__ = "market_context_snapshots"
    __table_args__ = (
        Index("ix_context_snap_symbol_tf_ts", "symbol", "timeframe", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    regime: Mapped[str] = mapped_column(String(32), nullable=False)
    confidence: Mapped[int] = mapped_column(Integer, nullable=False)
    session: Mapped[str] = mapped_column(String(32), nullable=False)
    volatility: Mapped[str] = mapped_column(String(16), nullable=False)
    trend_quality: Mapped[int] = mapped_column(Integer, nullable=False)
    efficiency: Mapped[int] = mapped_column(Integer, nullable=False)
    participation: Mapped[int] = mapped_column(Integer, nullable=False)
    overall_score: Mapped[int] = mapped_column(Integer, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=datetime.utcnow
    )
