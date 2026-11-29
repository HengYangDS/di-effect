"""Event-loop helpers for core runtime.

Responsibility: Find the event loop of the current context and keep one resource per loop.
Usage: Use when a runtime cache or waiter needs the current loop or a loop-local resource.
Boundary: No DI semantics, task scheduling or business logic.
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import threading
from collections.abc import Callable
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import weakref

# ============================================================================
# Types and Constants
# ============================================================================

_EVENT_LOOP_EXCEPTIONS = (AttributeError, RuntimeError)

# ============================================================================
# Public API
# ============================================================================


def get_event_loop_safe() -> asyncio.AbstractEventLoop:
    """Return an event loop suitable for the current context."""
    try:
        return asyncio.get_running_loop()
    except _EVENT_LOOP_EXCEPTIONS:
        return asyncio.get_event_loop()


def get_loop_resource(
    resources: "weakref.WeakKeyDictionary",
    lock: threading.Lock,
    factory: Callable[[], object],
) -> object:
    """Get or create a loop-local resource stored in a WeakKeyDictionary."""
    loop = get_event_loop_safe()
    with lock:
        resource = resources.get(loop)
        if resource is None:
            resource = factory()
            resources[loop] = resource
    return resource
