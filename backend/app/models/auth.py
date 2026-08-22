"""SQLAlchemy ORM models for authentication sessions."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from app.core import clock
from app.models.base import Base


class RefreshSessionModel(Base):
    """Server-side refresh-token sessions enabling rotation and revocation.

    Only the SHA-256 hash of each refresh token is stored — a database leak
    cannot be replayed against the login endpoint.
    """

    __tablename__ = "auth_refresh_sessions"

    id: Mapped[int] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(
        String(64), nullable=False, index=True
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, default=clock.now
    )
