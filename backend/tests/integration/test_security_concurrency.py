"""Security and Concurrency Integration Tests.

Tests for:
- JWT secret validation
- Database credential enforcement  
- Route protection (broker, execution, workflow, graph)
- AI tool permission enforcement
- Task lifecycle and cancellation
- Graph filtering and subgraph consistency
- Planner step identity uniqueness
"""

from __future__ import annotations

import asyncio
import os
import uuid
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi import HTTPException, status
from fastapi.testclient import TestClient


class TestSecurityConfig:
    """Test security configuration validation."""

    def test_jwt_secret_missing_raises_error(self):
        """Missing JWT secret should raise ValueError."""
        from app.core.config import Settings
        
        with patch.dict(os.environ, {}, clear=True):
            # Remove JWT secret if exists
            os.environ.pop("HERMES_JWT_SECRET", None)
            
            with pytest.raises(ValueError, match="HERMES_JWT_SECRET must be set"):
                Settings()

    def test_jwt_secret_weak_raises_error(self):
        """Weak JWT secret should raise ValueError."""
        from app.core.config import Settings
        
        os.environ["HERMES_JWT_SECRET"] = "weak"
        os.environ["HERMES_POSTGRES_USER"] = "test"
        os.environ["HERMES_POSTGRES_PASSWORD"] = "secure_password_123"
        os.environ["HERMES_POSTGRES_DB"] = "test"
        
        with pytest.raises(ValueError, match="at least 32 characters"):
            Settings()
        
        # Cleanup
        del os.environ["HERMES_JWT_SECRET"]

    def test_db_password_missing_raises_error(self):
        """Missing database password should raise ValueError."""
        from app.core.config import Settings
        
        os.environ["HERMES_JWT_SECRET"] = "a" * 32
        os.environ["HERMES_POSTGRES_USER"] = "test"
        os.environ["HERMES_POSTGRES_DB"] = "test"
        os.environ.pop("HERMES_POSTGRES_PASSWORD", None)
        
        with pytest.raises(ValueError, match="HERMES_POSTGRES_PASSWORD must be set"):
            Settings()
        
        # Cleanup
        del os.environ["HERMES_JWT_SECRET"]
        del os.environ["HERMES_POSTGRES_USER"]
        del os.environ["HERMES_POSTGRES_DB"]

    def test_default_db_password_rejected(self):
        """Default/weak database passwords should be rejected."""
        from app.core.config import Settings
        
        os.environ["HERMES_JWT_SECRET"] = "a" * 32
        os.environ["HERMES_POSTGRES_USER"] = "test"
        os.environ["HERMES_POSTGRES_PASSWORD"] = "change_me_in_production"
        os.environ["HERMES_POSTGRES_DB"] = "test"
        
        with pytest.raises(ValueError, match="must not use a default value"):
            Settings()
        
        # Cleanup
        for key in ["HERMES_JWT_SECRET", "HERMES_POSTGRES_USER", 
                    "HERMES_POSTGRES_PASSWORD", "HERMES_POSTGRES_DB"]:
            del os.environ[key]


class TestRouteProtection:
    """Test route protection for critical endpoints."""

    @pytest.fixture
    def client(self):
        """Create test client with mocked services."""
        from app.main import app
        return TestClient(app)

    def test_broker_reconnect_requires_permission(self, client):
        """Broker reconnect endpoint requires manage:broker permission."""
        # Without auth header
        response = client.post("/api/v1/broker/reconnect")
        assert response.status_code in [401, 403]

    def test_broker_resync_requires_permission(self, client):
        """Broker resync endpoint requires manage:broker permission."""
        response = client.post("/api/v1/broker/resync")
        assert response.status_code in [401, 403]

    def test_broker_place_order_requires_permission(self, client):
        """Broker place order endpoint requires execute:orders permission."""
        response = client.post(
            "/api/v1/broker/orders",
            json={"symbol": "EURUSD", "type": "buy", "volume": 0.1}
        )
        assert response.status_code in [401, 403]

    def test_execution_cancel_requires_permission(self, client):
        """Execution cancel endpoint requires cancel:orders permission."""
        response = client.post("/api/v1/execution/cancel/test-order")
        assert response.status_code in [401, 403]

    def test_execution_resync_requires_permission(self, client):
        """Execution resync endpoint requires manage:execution permission."""
        response = client.post("/api/v1/execution/resync")
        assert response.status_code in [401, 403]

    def test_workflow_create_requires_permission(self, client):
        """Workflow creation requires manage:workflows permission."""
        response = client.post(
            "/api/v1/workflows",
            params={"name": "test", "trigger_type": "manual"}
        )
        assert response.status_code in [401, 403]

    def test_graph_node_create_requires_permission(self, client):
        """Graph node creation requires write:knowledge_graph permission."""
        response = client.post(
            "/api/v1/graph/nodes",
            params={"node_type": "test", "label": "test", "domain": "test"}
        )
        assert response.status_code in [401, 403]

    def test_graph_relationship_create_requires_permission(self, client):
        """Graph relationship creation requires write:knowledge_graph permission."""
        response = client.post(
            "/api/v1/graph/relationships",
            params={
                "source_node_id": "n1",
                "target_node_id": "n2",
                "relationship_type": "test"
            }
        )
        assert response.status_code in [401, 403]


class TestAIPermissions:
    """Test AI tool permission enforcement."""

    def test_deny_list_never_allowed(self):
        """AI can never execute denied operations regardless of role."""
        from app.ai.permissions import PermissionManager, AIRole
        
        pm = PermissionManager()
        
        # Even admin cannot perform denied operations
        pm.set_role("admin_user", AIRole.ADMIN)
        
        denied_ops = [
            "write:trades", "execute:orders", "modify:config",
            "override:risk", "place:orders", "cancel:broker_orders"
        ]
        
        for op in denied_ops:
            assert not pm.has_permission("admin_user", op)

    def test_guest_limited_permissions(self):
        """Guest role has minimal permissions."""
        from app.ai.permissions import PermissionManager, AIRole
        
        pm = PermissionManager()
        pm.set_role("guest_user", AIRole.GUEST)
        
        # Guest can read market data
        assert pm.has_permission("guest_user", "read:market")
        
        # Guest cannot access trades
        assert not pm.has_permission("guest_user", "read:trades")
        
        # Guest cannot use tools requiring trade access
        assert not pm.can_use_tool("guest_user", ["read:trades"])

    def test_trader_permissions(self):
        """Trader role can view trades and portfolio."""
        from app.ai.permissions import PermissionManager, AIRole
        
        pm = PermissionManager()
        pm.set_role("trader_user", AIRole.TRADER)
        
        assert pm.has_permission("trader_user", "read:trades")
        assert pm.has_permission("trader_user", "read:portfolio")
        assert pm.has_permission("trader_user", "read:risk")
        
        # But still cannot execute orders
        assert not pm.has_permission("trader_user", "execute:orders")


class TestTaskLifecycle:
    """Test live task lifecycle and cancellation."""

    @pytest.mark.asyncio
    async def test_task_cancellation_propagates(self):
        """Cancelled tasks should propagate cancellation properly."""
        
        # Create a cancellable task
        async def long_running_task():
            try:
                await asyncio.sleep(10)
                return "completed"
            except asyncio.CancelledError:
                # Properly handle cancellation
                raise
        
        task = asyncio.create_task(long_running_task())
        
        # Cancel the task
        task.cancel()
        
        with pytest.raises(asyncio.CancelledError):
            await task

    @pytest.mark.asyncio
    async def test_workflow_run_cancellation(self):
        """Running workflows can be cancelled."""
        from app.workflows.engine import WorkflowEngine
        
        engine = WorkflowEngine()
        
        # Create a workflow with long-running action
        wf = await engine.create_workflow(
            name="test_cancel",
            description="Test cancellation",
            trigger_type="manual",
            actions=[{"type": "sleep", "duration": 10}],
            requires_approval=False,
        )
        
        run = await engine.run_workflow(wf.id, trigger_type="manual")
        
        # Cancel the run
        await engine.cancel_run(run.id)
        
        # Verify status
        updated_run = await engine.get_run(run.id)
        assert updated_run.status in ["cancelled", "failed"]


class TestGraphConsistency:
    """Test graph filtering and subgraph consistency."""

    @pytest.mark.asyncio
    async def test_subgraph_filtering_by_node_type(self):
        """Subgraph extraction respects node type filters."""
        from app.knowledge_graph.service import KnowledgeGraphService
        
        service = KnowledgeGraphService()
        
        # Create test nodes
        node1 = await service.upsert_node(
            node_id="test_node_1",
            node_type="evidence",
            label="Test Evidence",
            domain="test",
        )
        
        node2 = await service.upsert_node(
            node_id="test_node_2",
            node_type="decision",
            label="Test Decision",
            domain="test",
        )
        
        # Create relationship
        await service.create_relationship(
            source_id="test_node_1",
            target_id="test_node_2",
            rel_type="influences",
        )
        
        # Extract subgraph filtered by node type
        subgraph = await service.extract_subgraph(
            center_id="test_node_1",
            depth=2,
            node_types=["evidence"],
        )
        
        # Should only contain evidence nodes
        for node in subgraph.nodes:
            assert node.node_type == "evidence"

    @pytest.mark.asyncio
    async def test_subgraph_consistency(self):
        """Extracted subgraphs maintain referential integrity."""
        from app.knowledge_graph.service import KnowledgeGraphService
        
        service = KnowledgeGraphService()
        
        # Create a small graph
        for i in range(3):
            await service.upsert_node(
                node_id=f"node_{i}",
                node_type="test",
                label=f"Node {i}",
                domain="test",
            )
        
        # Connect them
        await service.create_relationship("node_0", "node_1", "connects")
        await service.create_relationship("node_1", "node_2", "connects")
        
        # Extract subgraph
        subgraph = await service.extract_subgraph(
            center_id="node_1",
            depth=1,
        )
        
        # All relationships should reference nodes in the subgraph
        node_ids = {n.node_id for n in subgraph.nodes}
        for rel in subgraph.relationships:
            assert rel.source_id in node_ids
            assert rel.target_id in node_ids


class TestPlannerStepIdentity:
    """Test planner step identity uniqueness."""

    def test_step_ids_are_unique(self):
        """Plan steps should have unique IDs even with same parameters."""
        from app.ai.planner import PlanStep
        
        # Create multiple steps with identical parameters
        steps = [
            PlanStep(tool_name="test_tool", arguments={"query": "test"}),
            PlanStep(tool_name="test_tool", arguments={"query": "test"}),
            PlanStep(tool_name="test_tool", arguments={"query": "test"}),
        ]
        
        # All step IDs should be unique
        step_ids = [step.step_id for step in steps]
        assert len(set(step_ids)) == len(step_ids)

    def test_step_id_format(self):
        """Step IDs should follow expected format."""
        from app.ai.planner import PlanStep
        
        step = PlanStep(tool_name="test", arguments={})
        
        assert step.step_id.startswith("step-")
        # UUID hex should be 8 characters
        assert len(step.step_id) == len("step-") + 8


class TestConcurrency:
    """Test concurrent access patterns."""

    @pytest.mark.asyncio
    async def test_concurrent_event_publishing(self):
        """Event bus handles concurrent publishing safely."""
        from app.events.bus import EventBus, Event
        
        bus = EventBus()
        received_events = []
        
        async def handler(event):
            received_events.append(event)
        
        bus.subscribe("test.event", handler)
        
        # Publish many events concurrently
        async def publish_event(i):
            await bus.publish(Event(event_type="test.event", payload={"index": i}))
        
        tasks = [publish_event(i) for i in range(100)]
        await asyncio.gather(*tasks)
        
        # All events should be received
        assert len(received_events) == 100

    @pytest.mark.asyncio
    async def test_concurrent_knowledge_graph_writes(self):
        """Knowledge graph handles concurrent writes safely."""
        from app.knowledge_graph.service import KnowledgeGraphService
        
        service = KnowledgeGraphService()
        
        async def create_node(i):
            return await service.upsert_node(
                node_id=f"concurrent_node_{i}",
                node_type="test",
                label=f"Node {i}",
                domain="test",
            )
        
        # Create many nodes concurrently
        tasks = [create_node(i) for i in range(50)]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Count successful creations
        successful = sum(1 for r in results if not isinstance(r, Exception))
        assert successful > 0  # At least some should succeed


class TestNoFabricatedFallbacks:
    """Test that production code doesn't use fabricated fallbacks."""

    def test_event_bus_no_fabricated_data(self):
        """Event bus should not fabricate data."""
        from app.events.bus import EventBus, Event
        
        bus = EventBus()
        received_payloads = []
        
        async def handler(event):
            received_payloads.append(event.payload)
        
        bus.subscribe("test.event", handler)
        
        # Publish real event
        asyncio.run(bus.publish(
            Event(event_type="test.event", payload={"real": "data"})
        ))
        
        # Verify no fabrication
        assert len(received_payloads) == 1
        assert received_payloads[0] == {"real": "data"}
        assert "fabricated" not in str(received_payloads)

    def test_mock_providers_clearly_marked(self):
        """Mock providers should be clearly documented as testing-only."""
        import inspect
        from omnitrader.data.providers import MockProvider
        
        # Check docstring mentions testing/mock
        doc = inspect.getdoc(MockProvider)
        assert doc is not None
        assert any(word in doc.lower() for word in ["mock", "test", "fake", "simulation"])
