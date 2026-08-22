"""Service-level tests for the authentication flow (app.auth.service)."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from app.auth.service import AuthService
from app.core.security import (
    decode_access_token,
    hash_refresh_token,
    permissions_for_role,
)
from app.models.base import Base


@pytest_asyncio.fixture
async def sqlite_session():
    engine = create_async_engine("sqlite+aiosqlite://")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with factory() as session:
        yield session
    await engine.dispose()


@pytest.fixture
def service() -> AuthService:
    return AuthService()


class TestRegistration:
    async def test_first_user_is_admin(self, service: AuthService):
        identity = await service.create_user(
            username="Arya", password="super-secret-1", email="a@x.io", role="viewer"
        )
        assert identity.role == "admin"
        assert identity.permissions == permissions_for_role("admin")

    async def test_second_user_keeps_requested_role(self, service: AuthService):
        await service.create_user(
            username="root", password="super-secret-1", email="r@x.io"
        )
        second = await service.create_user(
            username="trader1", password="super-secret-2", email="t@x.io", role="trader"
        )
        assert second.role == "trader"
        assert "execute:orders" in second.permissions

    async def test_duplicate_username_rejected(self, service: AuthService):
        await service.create_user(
            username="dup", password="super-secret-1", email="d@x.io"
        )
        with pytest.raises(ValueError, match="already taken"):
            await service.create_user(
                username="dup", password="another-pass-1", email="d2@x.io"
            )

    async def test_short_password_rejected(self, service: AuthService):
        with pytest.raises(ValueError, match="at least 8"):
            await service.create_user(
                username="shorty", password="abc", email="s@x.io"
            )

    async def test_registration_via_database(self, service: AuthService, sqlite_session):
        identity = await service.create_user(
            username="dbuser", password="super-secret-9", email="db@x.io",
            session=sqlite_session,
        )
        assert identity.role == "admin"  # first user overall (empty DB)
        fetched = await service.get_user_by_username("dbuser", sqlite_session)
        assert fetched is not None
        assert fetched.user_id == identity.user_id


class TestAuthentication:
    async def test_valid_credentials(self, service: AuthService):
        await service.create_user(
            username="login1", password="correct-horse-1", email="l@x.io"
        )
        identity = await service.authenticate("login1", "correct-horse-1")
        assert identity is not None
        assert identity.username == "login1"

    async def test_wrong_password(self, service: AuthService):
        await service.create_user(
            username="login2", password="correct-horse-2", email="l2@x.io"
        )
        assert await service.authenticate("login2", "wrong-password") is None

    async def test_unknown_user(self, service: AuthService):
        assert await service.authenticate("ghost", "whatever-pass") is None

    async def test_case_insensitive_username(self, service: AuthService):
        await service.create_user(
            username="mixedcase", password="correct-horse-3", email="m@x.io"
        )
        assert await service.authenticate("MixedCase", "correct-horse-3") is not None


class TestRefreshSessions:
    async def _user_and_pair(self, service: AuthService, username: str = "refresher"):
        identity = await service.create_user(
            username=username, password="super-secret-7", email=f"{username}@x.io"
        )
        return await service.issue_tokens(identity)

    async def test_issue_and_rotate(self, service: AuthService):
        pair = await self._user_and_pair(service)

        claims = decode_access_token(pair.access_token)
        assert claims["sub"] == pair.identity.user_id
        assert "manage:users" in claims["permissions"]

        resolved = await service.resolve_refresh_session(pair.refresh_token)
        assert resolved is not None
        identity, new_refresh = resolved
        assert identity.user_id == pair.identity.user_id
        assert new_refresh is not None
        assert new_refresh != pair.refresh_token

        # Old token must be dead after rotation.
        assert await service.resolve_refresh_session(pair.refresh_token) is None

    async def test_logout_revokes_token(self, service: AuthService):
        pair = await self._user_and_pair(service, "logout-user")
        assert await service.revoke_refresh_session(pair.refresh_token) is True
        assert await service.resolve_refresh_session(pair.refresh_token) is None

    async def test_unknown_token_rejected(self, service: AuthService):
        assert await service.resolve_refresh_session("no-such-token-value") is None

    async def test_expired_token_rejected(self, service: AuthService, monkeypatch):
        monkeypatch.setattr(
            AuthService,
            "_refresh_expiry",
            staticmethod(lambda: datetime.now(UTC) - timedelta(days=1)),
        )
        pair = await self._user_and_pair(service, "expired-user")
        assert await service.resolve_refresh_session(pair.refresh_token) is None

    async def test_only_hashes_are_stored(self, service: AuthService):
        pair = await self._user_and_pair(service, "hashcheck")
        stored_hashes = set(service._memory_sessions.keys())
        assert hash_refresh_token(pair.refresh_token) in stored_hashes
        assert pair.refresh_token not in stored_hashes
