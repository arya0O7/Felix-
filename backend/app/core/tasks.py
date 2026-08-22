"""Utilities for safely spawning fire-and-forget asyncio tasks.

``asyncio`` only keeps weak references to running tasks, so a bare
``loop.create_task(coro)`` can be garbage-collected before it completes.
Every background task spawned through :func:`spawn_background_task` is held
in a module-level set (with a done-callback that discards it) for its
lifetime, preventing premature collection and making dangling tasks
impossible.
"""

from __future__ import annotations

import asyncio
from collections.abc import Coroutine
from typing import Any

_background_tasks: set[asyncio.Task[Any]] = set()


def spawn_background_task(coro: Coroutine[Any, Any, Any]) -> asyncio.Task[Any] | None:
    """Schedule *coro* on the running loop while keeping a strong reference.

    Returns the created task, or ``None`` when called outside a running
    event loop (mirrors the ``RuntimeError`` guard previously duplicated at
    every call site).
    """
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        coro.close()
        return None
    task = loop.create_task(coro)
    _background_tasks.add(task)
    task.add_done_callback(_background_tasks.discard)
    return task
