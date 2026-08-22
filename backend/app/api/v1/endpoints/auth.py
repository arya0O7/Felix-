"""Authentication endpoints — real user accounts plus the dev token mint.

Real flow
---------
``POST /register``  bootstrap the first (admin) user, or manage:users-gated.
``POST /login``     username + password → access + rotating refresh token.
``POST /refresh``   exchange a valid refresh token for a new pair (rotation).
``POST /logout``    revoke a refresh session.
``GET  /me``        resolve the current bearer token to its identity.

This router is registered directly on the application rather than on
``api_v1_router`` — a login endpoint behind the auth requirement could never
be reached. Endpoints that need the caller's identity decode the bearer token
explicitly via :func:`current_principal_from_request`.

The legacy ``POST /token`` development endpoint is retained but refuses to
issue tokens in production environments.
"""

from __future__ import annotations

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.service import AuthService, get_auth_service
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    ALL_PERMISSIONS,
    create_access_token,
    current_principal_optional,
)

router = APIRouter(tags=["auth"])

PRODUCTION_ENVIRONMENTS = frozenset({"production", "prod"})

#: Kept for backwards compatibility with imports elsewhere.
DEV_PERMISSIONS: tuple[str, ...] = ALL_PERMISSIONS


class TokenRequest(BaseModel):
    """Requested identity for a development token."""

    subject: str = Field(default="dev", min_length=1, max_length=128)
    role: str = Field(default="admin", min_length=1, max_length=64)
    permissions: list[str] | None = Field(
        default=None,
        description="Defaults to every permission the API defines.",
    )


class TokenResponse(BaseModel):
    """Bearer token envelope."""

    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    subject: str
    role: str
    permissions: list[str]


@router.post("/token", response_model=TokenResponse)
async def issue_development_token(request: TokenRequest | None = None) -> TokenResponse:
    """Mint a JWT for local development.

    Raises:
        HTTPException: 403 when running in a production environment.
    """
    settings = get_settings()
    if settings.environment.lower() in PRODUCTION_ENVIRONMENTS:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=(
                "Development token issuance is disabled in production. "
                "Use /auth/login with a real account."
            ),
        )

    payload = request or TokenRequest()
    permissions = list(payload.permissions if payload.permissions is not None else DEV_PERMISSIONS)

    token = create_access_token(
        subject=payload.subject,
        role=payload.role,
        permissions=permissions,
    )
    return TokenResponse(
        access_token=token,
        expires_in_minutes=settings.access_token_expire_minutes,
        subject=payload.subject,
        role=payload.role,
        permissions=permissions,
    )


# ---------------------------------------------------------------------------
# Real authentication
# ---------------------------------------------------------------------------


class RegisterRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=8, max_length=128)
    email: str = Field(min_length=3, max_length=128)


class LoginRequest(BaseModel):
    username: str = Field(min_length=1, max_length=64)
    password: str = Field(min_length=1, max_length=128)


class RefreshRequest(BaseModel):
    refresh_token: str = Field(min_length=16, max_length=256)


class LogoutRequest(BaseModel):
    refresh_token: str = Field(min_length=16, max_length=256)


class IdentityResponse(BaseModel):
    user_id: str
    username: str
    email: str
    role: str
    permissions: list[str]
    is_active: bool = True


class AuthTokenResponse(TokenResponse):
    refresh_token: str
    user: IdentityResponse


@router.post("/register", response_model=AuthTokenResponse, status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
    ] = None,
    service: AuthService = Depends(get_auth_service),
    db: AsyncSession | None = Depends(get_db),
) -> AuthTokenResponse:
    """Create a user account.

    The **first** account in an empty system becomes an admin and needs no
    authentication. Afterwards registration requires an authenticated caller
    holding ``manage:users``.
    """
    if await service.count_users(db) > 0:
        principal = await current_principal_optional(credentials)
        if principal is None or not principal.has_permission("manage:users"):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Registration requires the 'manage:users' permission",
            )

    try:
        identity = await service.create_user(
            username=request.username,
            password=request.password,
            email=request.email,
            session=db,
        )
        pair = await service.issue_tokens(identity, db)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return _pair_to_response(pair)


@router.post("/login", response_model=AuthTokenResponse)
async def login(
    request: LoginRequest,
    service: AuthService = Depends(get_auth_service),
    db: AsyncSession | None = Depends(get_db),
) -> AuthTokenResponse:
    """Authenticate with username and password."""
    identity = await service.authenticate(request.username, request.password, db)
    if identity is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    pair = await service.issue_tokens(identity, db)
    return _pair_to_response(pair)


@router.post("/refresh", response_model=AuthTokenResponse)
async def refresh(
    request: RefreshRequest,
    service: AuthService = Depends(get_auth_service),
    db: AsyncSession | None = Depends(get_db),
) -> AuthTokenResponse:
    """Rotate a refresh token into a fresh access + refresh pair."""
    resolved = await service.resolve_refresh_session(request.refresh_token, session=db)
    if resolved is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    identity, new_refresh = resolved
    access_token = create_access_token(
        subject=identity.user_id,
        role=identity.role,
        permissions=identity.permissions,
    )
    return AuthTokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in_minutes=get_settings().access_token_expire_minutes,
        subject=identity.username,
        role=identity.role,
        permissions=identity.permissions,
        refresh_token=new_refresh or request.refresh_token,
        user=IdentityResponse(
            user_id=identity.user_id,
            username=identity.username,
            email=identity.email,
            role=identity.role,
            permissions=identity.permissions,
            is_active=identity.is_active,
        ),
    )


@router.post("/logout")
async def logout(
    request: LogoutRequest,
    service: AuthService = Depends(get_auth_service),
    db: AsyncSession | None = Depends(get_db),
) -> dict[str, bool]:
    """Revoke a refresh session so its token can no longer be rotated."""
    revoked = await service.revoke_refresh_session(request.refresh_token, db)
    return {"revoked": revoked}


@router.get("/me", response_model=IdentityResponse)
async def whoami(
    credentials: Annotated[
        HTTPAuthorizationCredentials | None, Depends(HTTPBearer(auto_error=False))
    ] = None,
) -> IdentityResponse:
    """Resolve the current bearer token to its identity claims."""
    principal = await current_principal_optional(credentials)
    if principal is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return IdentityResponse(
        user_id=principal.subject,
        username=principal.subject,
        email="",
        role=principal.role,
        permissions=sorted(principal.permissions),
    )


def _pair_to_response(pair) -> AuthTokenResponse:
    return AuthTokenResponse(
        access_token=pair.access_token,
        token_type="bearer",
        expires_in_minutes=pair.expires_in_minutes,
        subject=pair.identity.username,
        role=pair.identity.role,
        permissions=pair.identity.permissions,
        refresh_token=pair.refresh_token,
        user=IdentityResponse(
            user_id=pair.identity.user_id,
            username=pair.identity.username,
            email=pair.identity.email,
            role=pair.identity.role,
            permissions=pair.identity.permissions,
            is_active=pair.identity.is_active,
        ),
    )
