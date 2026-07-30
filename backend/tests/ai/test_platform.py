"""Tests for AI Platform — full pipeline, tools, memory, permissions."""

import pytest
from app.ai.platform import AIPlatform
from app.ai.conversations import ConversationManager, Conversation
from app.ai.permissions import AIRole, PermissionManager
from app.ai.memory import AIMemory
from app.ai.cache import AICache
from app.ai.config import AIConfig
from app.ai.tools import ToolRegistry, ToolSchema


@pytest.fixture
def platform():
    return AIPlatform()


class TestGeneratePipeline:
    async def test_generate_returns_response(self, platform):
        result = await platform.generate(
            prompt="What is the market structure?",
            workflow="copilot",
            use_cache=False,
            retrieve_context=False,
        )
        assert "response" in result
        assert result["cached"] is False

    async def test_generate_with_context_retrieval(self, platform):
        result = await platform.generate(
            prompt="trades this week",
            workflow="copilot",
            use_cache=False,
            retrieve_context=True,
        )
        assert "sources" in result

    async def test_generate_caches_response(self, platform):
        r1 = await platform.generate(
            prompt="test cache query",
            workflow="copilot",
            use_cache=True,
            retrieve_context=False,
        )
        assert r1["cached"] is False
        r2 = await platform.generate(
            prompt="test cache query",
            workflow="copilot",
            use_cache=True,
            retrieve_context=False,
        )
        assert r2["cached"] is True
        assert r1["response"] == r2["response"]


class TestTools:
    def test_register_tool(self, platform):
        platform.tools.register(
            ToolSchema(name="test_tool", description="Test"),
            handler=None,
        )
        assert platform.tools.count() >= 1

    def test_list_tools(self, platform):
        tools = platform.tools.list_tools()
        assert isinstance(tools, list)

    def test_to_openai_format(self, platform):
        platform.tools.register(ToolSchema(
            name="test_tool", description="Test tool",
            input_schema={"type": "object", "properties": {"q": {"type": "string"}}},
        ))
        oai = platform.tools.to_openai_tools(["test_tool"])
        assert len(oai) == 1
        assert oai[0]["function"]["name"] == "test_tool"


class TestPermissions:
    def test_default_role(self, platform):
        role = platform.permissions.get_role("unknown_user")
        assert role == AIRole.GUEST

    def test_set_and_get_role(self, platform):
        platform.permissions.set_role("alice", AIRole.TRADER)
        assert platform.permissions.get_role("alice") == AIRole.TRADER

    def test_guest_permissions(self, platform):
        perms = platform.permissions.get_available_permissions("unknown")
        assert "read:market" in perms
        assert "read:trades" not in perms

    def test_trader_permissions(self, platform):
        platform.permissions.set_role("bob", AIRole.TRADER)
        perms = platform.permissions.get_available_permissions("bob")
        assert "read:trades" in perms
        assert "read:system" not in perms

    def test_admin_permissions(self, platform):
        platform.permissions.set_role("charlie", AIRole.ADMIN)
        perms = platform.permissions.get_available_permissions("charlie")
        assert "read:system" in perms
        assert "read:config" in perms

    def test_deny_list_blocks_trades(self, platform):
        platform.permissions.set_role("charlie", AIRole.ADMIN)
        assert platform.permissions.has_permission("charlie", "place:orders") is False
        assert platform.permissions.has_permission("charlie", "execute:orders") is False

    def test_tool_permission_check(self, platform):
        assert platform.permissions.can_use_tool("guest", []) is True
        assert platform.permissions.can_use_tool("guest", ["read:trades"]) is False
        platform.permissions.set_role("trader", AIRole.TRADER)
        assert platform.permissions.can_use_tool("trader", ["read:trades"]) is True


class TestMemory:
    async def test_short_term_memory(self, platform):
        platform.memory.short_term.store("last_query", "test")
        assert platform.memory.short_term.retrieve("last_query") == "test"
        platform.memory.short_term.clear()
        assert platform.memory.short_term.retrieve("last_query") is None

    async def test_working_memory(self, platform):
        platform.memory.working.add("trade", "Opened EURUSD position")
        recent = platform.memory.working.get_recent(5)
        assert len(recent) >= 1
        assert recent[0]["content"] == "Opened EURUSD position"

    async def test_long_term_memory(self, platform):
        platform.memory.long_term.set_preference("theme", "dark")
        assert platform.memory.long_term.get_preference("theme") == "dark"
        assert platform.memory.long_term.get_preference("missing", "default") == "default"

    async def test_facts(self, platform):
        platform.memory.long_term.add_fact("Gold trades well in London", source="observation")
        facts = platform.memory.long_term.search_facts("Gold")
        assert len(facts) == 1

    async def test_get_context(self, platform):
        ctx = platform.memory.get_context()
        assert "short_term" in ctx
        assert "working_recent" in ctx
        assert "preferences" in ctx


class TestCache:
    async def test_cache_hit(self):
        cache = AICache(ttl_seconds=300)
        cache.set("test prompt", "cached response")
        result = cache.get("test prompt")
        assert result == "cached response"
        assert cache.hit_rate() > 0

    async def test_cache_miss(self):
        cache = AICache()
        result = cache.get("nonexistent prompt")
        assert result is None

    async def test_cache_stats(self):
        cache = AICache()
        cache.set("q", "a")
        cache.get("q")
        cache.get("missing")
        stats = cache.stats()
        assert stats["hits"] >= 1
        assert stats["misses"] >= 1

    async def test_cache_clear(self):
        cache = AICache()
        cache.set("q", "a")
        cache.clear()
        assert cache.get("q") is None


class TestConfig:
    def test_default_config(self):
        config = AIConfig()
        wf = config.get_workflow_config("copilot")
        assert "model" in wf
        assert "temperature" in wf

    def test_set_workflow(self):
        config = AIConfig()
        config.set_workflow("custom", {"model": "test-model", "temperature": 0.5})
        wf = config.get_workflow_config("custom")
        assert wf["model"] == "test-model"

    def test_unknown_workflow_uses_defaults(self):
        config = AIConfig()
        wf = config.get_workflow_config("nonexistent")
        assert wf["model"] == config.get("default_model")


class TestConversations:
    async def test_create_conversation(self):
        mgr = ConversationManager()
        conv = mgr.get_or_create()
        assert conv.id is not None
        conv.add_user_message("hello")
        assert len(conv.messages) == 1

    async def test_preserve_conversation_id(self):
        mgr = ConversationManager()
        conv1 = mgr.get_or_create("test-123")
        conv2 = mgr.get_or_create("test-123")
        assert conv1.id == conv2.id

    async def test_history(self):
        mgr = ConversationManager()
        conv = mgr.get_or_create("h1")
        conv.add_user_message("hi")
        conv.add_assistant_message("hello")
        history = mgr.get_history("h1")
        assert len(history) == 2
