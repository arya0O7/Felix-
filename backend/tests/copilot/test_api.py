"""Tests for Copilot API endpoints."""

import pytest


class TestChat:
    async def test_chat_returns_response(self, client):
        resp = await client.post(
            "/api/v1/copilot/chat",
            json={"message": "What is the current market structure?"},
        )
        assert resp.status_code == 200
        data = resp.json()
        assert "message" in data
        assert "conversation_id" in data
        assert data["tool_used"] == "market"

    async def test_chat_with_conversation_id(self, client):
        resp1 = await client.post(
            "/api/v1/copilot/chat",
            json={"message": "hello"},
        )
        cid = resp1.json()["conversation_id"]

        resp2 = await client.post(
            "/api/v1/copilot/chat",
            json={"message": "show me my trades", "conversation_id": cid},
        )
        assert resp2.status_code == 200
        assert resp2.json()["conversation_id"] == cid

    async def test_chat_trade_query(self, client):
        resp = await client.post(
            "/api/v1/copilot/chat",
            json={"message": "Why was trade 152 rejected?"},
        )
        assert resp.status_code == 200
        assert resp.json()["tool_used"] == "trade"

    async def test_chat_risk_query(self, client):
        resp = await client.post(
            "/api/v1/copilot/chat",
            json={"message": "What is my risk budget?"},
        )
        assert resp.status_code == 200
        assert resp.json()["tool_used"] == "risk"

    async def test_chat_unknown_query(self, client):
        resp = await client.post(
            "/api/v1/copilot/chat",
            json={"message": "hello"},
        )
        assert resp.status_code == 200
        assert resp.json()["tool_used"] is None


class TestHistory:
    async def test_get_history_empty(self, client):
        resp = await client.get("/api/v1/copilot/history?conversation_id=nonexistent")
        assert resp.status_code == 200
        assert resp.json() == []

    async def test_get_history_after_chat(self, client):
        resp1 = await client.post(
            "/api/v1/copilot/chat",
            json={"message": "Show my portfolio exposure"},
        )
        cid = resp1.json()["conversation_id"]

        resp2 = await client.get(f"/api/v1/copilot/history?conversation_id={cid}")
        assert resp2.status_code == 200
        history = resp2.json()
        assert len(history) >= 2


class TestTools:
    async def test_get_tools(self, client):
        resp = await client.get("/api/v1/copilot/tools")
        assert resp.status_code == 200
        tools = resp.json()
        assert len(tools) == 10
        assert any(t["name"] == "trade" for t in tools)
        assert any(t["name"] == "risk" for t in tools)
        assert any(t["name"] == "market" for t in tools)


class TestSearch:
    async def test_search(self, client):
        resp = await client.post(
            "/api/v1/copilot/search",
            params={"query": "gold trade rejection"},
        )
        assert resp.status_code == 200
