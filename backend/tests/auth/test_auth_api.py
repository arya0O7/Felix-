"""API-level tests for the authentication endpoints."""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app


def _client() -> TestClient:
    return TestClient(app)


class TestDevelopmentToken:
    def test_dev_token_still_works_outside_production(self):
        client = _client()
        resp = client.post("/api/v1/auth/token", json={"subject": "tester"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["access_token"]
        assert "manage:users" in body["permissions"]


class TestRegisterAndLoginFlow:
    def test_bootstrap_admin_then_login_refresh_logout(self):
        client = _client()
        service = __import__(
            "app.auth.service", fromlist=["get_auth_service"]
        ).get_auth_service()
        # Reset singleton state so the bootstrap rule applies to this test.
        service._memory_users.clear()
        service._memory_sessions.clear()

        # First registration is open and yields an admin.
        resp = client.post(
            "/api/v1/auth/register",
            json={
                "username": "bootstrap",
                "password": "super-secret-1",
                "email": "b@x.io",
            },
        )
        assert resp.status_code == 201, resp.text
        body = resp.json()
        assert body["user"]["role"] == "admin"
        access, refresh = body["access_token"], body["refresh_token"]

        # Second registration without credentials is rejected.
        resp = client.post(
            "/api/v1/auth/register",
            json={"username": "nope", "password": "super-secret-2", "email": "n@x.io"},
        )
        assert resp.status_code == 403

        # Login with valid credentials.
        resp = client.post(
            "/api/v1/auth/login",
            json={"username": "bootstrap", "password": "super-secret-1"},
        )
        assert resp.status_code == 200
        login_body = resp.json()
        assert login_body["user"]["username"] == "bootstrap"
        new_refresh = login_body["refresh_token"]

        # /me resolves the access token.
        resp = client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {login_body['access_token']}"})
        assert resp.status_code == 200
        assert resp.json()["role"] == "admin"

        # Rotation invalidates the presented refresh token.
        resp = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
        assert resp.status_code == 200
        rotated = resp.json()["refresh_token"]

        resp = client.post("/api/v1/auth/refresh", json={"refresh_token": new_refresh})
        assert resp.status_code == 401

        # Logout revokes the rotated token.
        resp = client.post("/api/v1/auth/logout", json={"refresh_token": rotated})
        assert resp.status_code == 200
        resp = client.post("/api/v1/auth/refresh", json={"refresh_token": rotated})
        assert resp.status_code == 401

        _ = access, refresh

    def test_login_rejects_bad_credentials(self):
        client = _client()
        resp = client.post(
            "/api/v1/auth/login", json={"username": "ghost-user", "password": "whatever-pass"}
        )
        assert resp.status_code == 401


class TestDevTokenProductionGuard:
    def test_disabled_in_production(self, monkeypatch):
        settings = get_settings()
        monkeypatch.setattr(settings, "environment", "production")
        resp = _client().post("/api/v1/auth/token")
        assert resp.status_code == 403
