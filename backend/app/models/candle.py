"""Candle ORM model.

Represents OHLCV candle data stored in PostgreSQL.

Architectural decision: The (symbol, timeframe, timestamp) tuple is the
natural composite primary key for candle data. We also add an auto-incrementing
id for ORM convenience and a unique constraint on the composite key to
prevent duplicate inserts. The provider field tracks which data source
supplied the candle, enabling reconciliation when multiple providers serve
the same symbol.

Indexing strategy:
  - (symbol, timeframe, timestamp) — primary query pattern for candle retrieval
  - (symbol, timeframe) — symbol/timeframe listing and gap detection
  - timestamp — time-range queries across symbols
"""

from datetime import datetime

from sqlalchemy import DateTime, Float, Index, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class CandleModel(Base):
    """OHLCV candle data stored in PostgreSQL."""

    __tablename__ = "candles"
    __table_args__ = (
        UniqueConstraint(
            "symbol", "timeframe", "timestamp", name="uq_candle_symbol_tf_ts"
        ),
        Index("ix_candle_symbol_tf_ts", "symbol", "timeframe", "timestamp"),
        Index("ix_candle_symbol_tf", "symbol", "timeframe"),
        Index("ix_candle_timestamp", "timestamp"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    open: Mapped[float] = mapped_column(Float, nullable=False)
    high: Mapped[float] = mapped_column(Float, nullable=False)
    low: Mapped[float] = mapped_column(Float, nullable=False)
    close: Mapped[float] = mapped_column(Float, nullable=False)
    volume: Mapped[float] = mapped_column(Float, nullable=False, default=0.0)
    provider: Mapped[str] = mapped_column(String(32), nullable=False, default="mt5")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=datetime.utcnow,
    )

    def __repr__(self) -> str:
        return (
            f"<Candle {self.symbol} {self.timeframe} "
            f"{self.timestamp.isoformat()} O={self.open} H={self.high} "
            f"L={self.low} C={self.close} V={self.volume}>"
        )
