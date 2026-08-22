"""Authentication service — user accounts, login, and refresh sessions.

Persistence is database-optional, following the project convention: when no
session (or session factory) is available the service degrades to in-memory
state so development without Postgres still supports the full flow.

Security properties:
* Passwords are bcrypt-hashed (``app.core.security.hash_password``).
* Refresh tokens are high-entropy opaque strings; only their SHA-256 hashes
  are stored, and each refresh **rotates** — the previous token is revoked.
* The first registered user becomes an admin (bootstrap); afterwards
  registration requires the ``manage:users`` permission.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from sqlalchemy import func, select, text

from app.core.config import get_settings
from app.core.security import (
    create_access_token,
    hash_password,
    hash_refresh_token,
    permissions_for_role,
    verify_password,
)
from app.models.auth import RefreshSessionModel
from app.models.mission_control import UserModel

if TYPE_CHECKING:
    from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class AuthIdentity:
    """A resolved user identity with its effective permission grants."""

    user_id: str
    username: str
    email: str
    role: str
    permissions: list[str]
    is_active: bool = True


@dataclass(frozen=True)
class TokenPair:
    """Access + refresh token envelope for a fresh login or rotation."""

    access_token: str
    refresh_token: str
    expires_in_minutes: int
    identity: AuthIdentity


class AuthService:
    """User store + credential verification + refresh-session lifecycle."""

    def __init__(self) -> None:
        # In-memory fallbacks used whenever no usable database session exists.
        self._memory_users: dict[str, dict[str, Any]] = {}
        self._memory_sessions: dict[str, dict[str, Any]] = {}

    async def _use_db(self, session: AsyncSession | None) -> bool:
        """True when *session* is present AND actually reachable.

        Mirrors the project convention of degrading gracefully: an unreachable
        or misconfigured Postgres must not take login down — the in-memory
        store keeps the flow working (dev/test mode).
        """
        if session is None:
            return False
        try:
            await session.execute(text("SELECT 1"))
            return True
        except Exception as exc:
            logger.warning("Auth DB unusable (%s); using in-memory fallback", exc.__class__.__name__)
            return False

    # --- users -------------------------------------------------------------

    async def count_users(self, session: AsyncSession | None = None) -> int:
        if not await self._use_db(session):
            return len(self._memory_users)
        res = await session.execute(select(func.count()).select_from(UserModel))
        return int(res.scalar_one())

    def _effective_permissions(self, role: str, stored: list[str] | None) -> list[str]:
        return list(stored) if stored else permissions_for_role(role)

    def _identity_from_row(self, row: UserModel) -> AuthIdentity:
        return AuthIdentity(
            user_id=row.user_id,
            username=row.username,
            email=row.email,
            role=row.role,
            permissions=self._effective_permissions(row.role, row.permissions_json),
            is_active=row.is_active,
        )

    def _identity_from_memory(self, record: dict[str, Any]) -> AuthIdentity:
        return AuthIdentity(
            user_id=record["user_id"],
            username=record["username"],
            email=record["email"],
            role=record["role"],
            permissions=self._effective_permissions(record["role"], record.get("permissions")),
            is_active=record["is_active"],
        )

    async def get_user_by_username(
        self, username: str, session: AsyncSession | None = None
    ) -> AuthIdentity | None:
        if not await self._use_db(session):
            record = self._memory_users.get(username.lower())
            return self._identity_from_memory(record) if record else None
        res = await session.execute(
            select(UserModel).where(UserModel.username == username.lower())
        )
        row = res.scalar_one_or_none()
        return self._identity_from_row(row) if row else None

    async def create_user(
        self,
        *,
        username: str,
        password: str,
        email: str,
        role: str = "viewer",
        session: AsyncSession | None = None,
    ) -> AuthIdentity:
        """Register a user. The first user in an empty system becomes admin."""
        username_l = username.strip().lower()
        if not username_l:
            raise ValueError("Username must not be empty")
        if len(password) < 8:
            raise ValueError("Password must be at least 8 characters")

        existing = await self.get_user_by_username(username_l, session)
        if existing is not None:
            raise ValueError(f"Username already taken: {username_l}")

        is_first = await self.count_users(session) == 0
        effective_role = "admin" if is_first else role.lower()

        password_hash = hash_password(password)
        now = datetime.now(UTC)

        if not await self._use_db(session):
            self._memory_users[username_l] = {
                "user_id": f"usr_{uuid4().hex[:12]}",
                "username": username_l,
                "email": email,
                "password_hash": password_hash,
                "role": effective_role,
                "permissions": None,
                "is_active": True,
                "created_at": now,
            }
            return await self.get_user_by_username(username_l, None)

        row = UserModel(
            user_id=f"usr_{uuid4().hex[:12]}",
            username=username_l,
            email=email,
            password_hash=password_hash,
            role=effective_role,
            permissions_json=None,
            is_active=True,
            created_at=now,
        )
        session.add(row)
        await session.flush()
        return self._identity_from_row(row)

    async def authenticate(
        self, username: str, password: str, session: AsyncSession | None = None
    ) -> AuthIdentity | None:
        """Verify credentials; returns the identity or None."""
        username_l = username.strip().lower()
        if not await self._use_db(session):
            record = self._memory_users.get(username_l)
            if not record or not record["is_active"]:
                return None
            if not verify_password(password, record["password_hash"]):
                return None
            return self._identity_from_memory(record)

        res = await session.execute(
            select(UserModel).where(UserModel.username == username_l)
        )
        row = res.scalar_one_or_none()
        if row is None or not row.is_active or not row.password_hash:
            # Constant-shape failure: do not reveal whether the user exists.
            return None
        if not verify_password(password, row.password_hash):
            return None
        return self._identity_from_row(row)

    # --- refresh sessions ---------------------------------------------------

    @staticmethod
    def _refresh_expiry() -> datetime:
        days = get_settings().refresh_token_expire_days
        return datetime.now(UTC) + timedelta(days=days)

    async def _store_refresh_session(
        self, user_id: str, raw_token: str, session: AsyncSession | None
    ) -> datetime:
        expires_at = self._refresh_expiry()
        token_hash = hash_refresh_token(raw_token)
        if not await self._use_db(session):
            self._memory_sessions[token_hash] = {
                "user_id": user_id,
                "expires_at": expires_at,
                "revoked": False,
            }
            return expires_at
        session.add(
            RefreshSessionModel(
                id=f"ses_{uuid4().hex[:12]}",
                user_id=user_id,
                token_hash=token_hash,
                expires_at=expires_at,
                revoked=False,
                created_at=datetime.now(UTC),
            )
        )
        await session.flush()
        return expires_at

    async def issue_tokens(
        self, identity: AuthIdentity, session: AsyncSession | None = None
    ) -> TokenPair:
        """Create a fresh access + refresh token pair for *identity*."""
        from app.core.security import create_refresh_token

        refresh_token = create_refresh_token()
        await self._store_refresh_session(identity.user_id, refresh_token, session)

        access_token = create_access_token(
            subject=identity.user_id,
            role=identity.role,
            permissions=identity.permissions,
        )
        return TokenPair(
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in_minutes=get_settings().access_token_expire_minutes,
            identity=identity,
        )

    async def resolve_refresh_session(
        self, raw_token: str, *, rotate: bool = True, session: AsyncSession | None = None
    ) -> tuple[AuthIdentity, str | None] | None:
        """Validate a refresh token.

        Returns ``(identity, new_refresh_token)`` when valid — rotating (i.e.
        revoking the presented token and issuing a replacement) by default —
        or ``None`` when unknown/expired/revoked.
        """
        token_hash = hash_refresh_token(raw_token)
        user_id: str | None
        expires_at: datetime

        if not await self._use_db(session):
            record = self._memory_sessions.get(token_hash)
            if not record or record["revoked"]:
                return None
            user_id = record["user_id"]
            expires_at = record["expires_at"]
        else:
            res = await session.execute(
                select(RefreshSessionModel).where(RefreshSessionModel.token_hash == token_hash)
            )
            row = res.scalar_one_or_none()
            if row is None or row.revoked:
                return None
            user_id = row.user_id
            expires_at = row.expires_at

        if expires_at <= datetime.now(UTC):
            return None

        identity = await self._identity_by_user_id(user_id, session)
        if identity is None:
            return None

        new_token: str | None = None
        if rotate:
            await self.revoke_refresh_session(raw_token, session)
            new_token = await self._issue_refresh_only(identity.user_id, session)

        return identity, new_token

    async def _identity_by_user_id(
        self, user_id: str, session: AsyncSession | None
    ) -> AuthIdentity | None:
        if not await self._use_db(session):
            for record in self._memory_users.values():
                if record["user_id"] == user_id:
                    return self._identity_from_memory(record)
            return None
        res = await session.execute(
            select(UserModel).where(UserModel.user_id == user_id)
        )
        row = res.scalar_one_or_none()
        return self._identity_from_row(row) if row else None

    async def _issue_refresh_only(
        self, user_id: str, session: AsyncSession | None
    ) -> str:
        from app.core.security import create_refresh_token

        token = create_refresh_token()
        await self._store_refresh_session(user_id, token, session)
        return token

    async def revoke_refresh_session(
        self, raw_token: str, session: AsyncSession | None = None
    ) -> bool:
        token_hash = hash_refresh_token(raw_token)
        if not await self._use_db(session):
            record = self._memory_sessions.get(token_hash)
            if not record or record["revoked"]:
                return False
            record["revoked"] = True
            return True
        res = await session.execute(
            select(RefreshSessionModel).where(RefreshSessionModel.token_hash == token_hash)
        )
        row = res.scalar_one_or_none()
        if row is None or row.revoked:
            return False
        row.revoked = True
        await session.flush()
        return True


_service: AuthService | None = None


def get_auth_service() -> AuthService:
    """Process-wide singleton (in-memory fallback state lives here)."""
    global _service
    if _service is None:
        _service = AuthService()
    return _service
