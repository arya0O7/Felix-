"""Security utilities and authentication helpers.

This module provides password hashing, JWT token management, and
authentication dependencies. It is prepared here as infrastructure
and will be activated when user authentication is implemented.

Architectural decision: We use bcrypt for password hashing and PyJWT for
token management. Secrets and keys are loaded from environment variables
to prevent accidental exposure in source control.
"""

import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Annotated, Any

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import get_settings

# bcrypt only considers the first 72 bytes of any input; newer bcrypt releases
# (5.x) raise on longer inputs instead of silently truncating, so truncate
# explicitly to keep behaviour deterministic.
_BCRYPT_MAX_BYTES = 72


def _bcrypt_bytes(password: str) -> bytes:
    return password.encode("utf-8")[:_BCRYPT_MAX_BYTES]
bearer_scheme = HTTPBearer(auto_error=False)

#: Every permission string asserted by ``require_permissions`` across the API.
ALL_PERMISSIONS: tuple[str, ...] = (
    "cancel:orders",
    "execute:orders",
    "manage:ai",
    "manage:broker",
    "manage:execution",
    "manage:users",
    "manage:workflows",
    "read:config",
    "read:metrics",
    "read:permissions",
    "read:system",
    "search:knowledge_graph",
    "use:agents",
    "use:ai",
    "use:copilot",
    "write:knowledge_graph",
)

_READ_PERMISSIONS = frozenset(
    p for p in ALL_PERMISSIONS if p.startswith(("read:", "search:"))
)
_TRADE_PERMISSIONS = frozenset(
    {"execute:orders", "cancel:orders", *list(_READ_PERMISSIONS)}
)
_MANAGE_PERMISSIONS = frozenset(
    p for p in ALL_PERMISSIONS if p.startswith("manage:")
)

#: Role-based permission grants. Unknown roles degrade to viewer.
ROLE_PERMISSIONS: dict[str, frozenset[str]] = {
    "admin": frozenset(ALL_PERMISSIONS) | _MANAGE_PERMISSIONS,
    "trader": _TRADE_PERMISSIONS,
    "viewer": _READ_PERMISSIONS,
    "guest": frozenset(),
}


def normalize_role(role: str) -> str:
    """Map legacy/free-text role names onto the canonical RBAC roles."""
    role_l = (role or "").strip().lower()
    if role_l in ROLE_PERMISSIONS:
        return role_l
    if role_l in {"administrator", "root"}:
        return "admin"
    if role_l in {"operator", "manager"}:
        return "trader"
    return "viewer"


def permissions_for_role(role: str) -> list[str]:
    """Resolve the permission set granted to a canonical role."""
    return sorted(ROLE_PERMISSIONS.get(normalize_role(role), _READ_PERMISSIONS))


def hash_refresh_token(token: str) -> str:
    """SHA-256 of a refresh token — only hashes are stored server-side."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_refresh_token() -> str:
    """Generate a high-entropy opaque refresh token."""
    return secrets.token_urlsafe(48)


@dataclass(frozen=True)
class AuthPrincipal:
    """Authenticated identity carried through request dependencies."""

    subject: str
    role: str
    permissions: frozenset[str]

    def has_permission(self, permission: str) -> bool:
        return permission in self.permissions


def _settings():
    return get_settings()


def hash_password(password: str) -> str:
    """Hash a plain-text password using bcrypt."""
    return bcrypt.hashpw(_bcrypt_bytes(password), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against a bcrypt hash."""
    try:
        return bcrypt.checkpw(
            _bcrypt_bytes(plain_password), hashed_password.encode("utf-8")
        )
    except ValueError:
        # Malformed hash in storage — treat as verification failure.
        return False


def create_access_token(
    subject: str,
    expires_delta: timedelta | None = None,
    role: str = "guest",
    permissions: list[str] | None = None,
) -> str:
    """Create a JWT access token with an expiration claim."""
    settings = _settings()
    expire = datetime.now(UTC) + (
        expires_delta or timedelta(minutes=settings.access_token_expire_minutes)
    )
    payload = {
        "sub": subject,
        "role": role,
        "permissions": permissions or [],
        "iat": datetime.now(UTC),
        "exp": expire,
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token."""
    settings = _settings()
    return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])


def _principal_from_payload(payload: dict[str, Any]) -> AuthPrincipal | None:
    """Build a principal from decoded JWT claims; None when claims invalid."""
    subject = payload.get("sub")
    if not isinstance(subject, str) or not subject:
        return None
    role = payload.get("role", "guest")
    permissions = payload.get("permissions", [])
    if not isinstance(role, str) or not isinstance(permissions, list):
        return None
    return AuthPrincipal(subject, role, frozenset(str(p) for p in permissions))


async def current_principal_optional(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> AuthPrincipal | None:
    """Resolve an optional bearer token to a principal.

    Returns ``None`` when the token is missing or invalid — for endpoints that
    must be reachable unauthenticated (login, registration bootstrap) but can
    escalate privileges when a valid token is presented.
    """
    if credentials is None:
        return None
    try:
        payload = decode_access_token(credentials.credentials)
    except (jwt.InvalidTokenError, ValueError, TypeError):
        return None
    return _principal_from_payload(payload)


async def get_current_principal(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> AuthPrincipal:
    """Authenticate the request and return its principal."""
    settings = _settings()
    if not settings.auth_required:
        raise RuntimeError("Authentication cannot be disabled")
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = decode_access_token(credentials.credentials)
    except (jwt.InvalidTokenError, ValueError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc
    principal = _principal_from_payload(payload)
    if principal is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired authentication token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return principal


def require_permissions(*permissions: str):
    """Build a dependency requiring every listed permission."""

    async def dependency(
        principal: Annotated[AuthPrincipal, Depends(get_current_principal)],
    ) -> AuthPrincipal:
        missing = [p for p in permissions if not principal.has_permission(p)]
        if missing:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={"error": "Insufficient permissions", "missing": missing},
            )
        return principal

    return dependency
