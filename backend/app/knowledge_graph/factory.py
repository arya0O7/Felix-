"""Knowledge Graph Service Factory (Phase 18).

Handles creation and wiring of all knowledge graph components
for the application lifespan.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from app.events.bus import EventBus
from app.knowledge_graph.events import register_knowledge_graph_event_handlers
from app.knowledge_graph.service import (
    KnowledgeGraphService,
    set_knowledge_graph_service,
)

logger = logging.getLogger(__name__)


def create_knowledge_graph_service(
    event_bus: EventBus,
    session_factory: Any,
) -> KnowledgeGraphService:
    """Create and wire the knowledge graph service.

    Args:
        event_bus: Global event bus instance
        session_factory: Callable that returns a new AsyncSession

    Returns:
        Configured KnowledgeGraphService
    """
    service = KnowledgeGraphService(session_factory=session_factory)
    set_knowledge_graph_service(service)

    # Register event handlers so the graph auto-builds from domain events
    register_knowledge_graph_event_handlers(
        event_bus=event_bus,
        graph_service=service,
    )

    logger.info("Knowledge Graph service initialized and event handlers registered")
    return service


@asynccontextmanager
async def managed_knowledge_graph(
    event_bus: EventBus,
    session_factory: Any,
) -> AsyncIterator[KnowledgeGraphService]:
    """Context manager for lifecycle-managed graph service.

    Usage in lifespan:
        async with managed_knowledge_graph(event_bus, session_factory) as kg:
            yield {"kg": kg}
    """
    service = create_knowledge_graph_service(event_bus, session_factory)
    try:
        yield service
    finally:
        logger.info("Knowledge Graph service shutting down")
