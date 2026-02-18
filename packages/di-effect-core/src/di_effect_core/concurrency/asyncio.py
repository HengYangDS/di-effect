"""Async coordination utilities for core runtime.

Responsibility: Provide helpers for async execution and thread bridging.
Usage: Use internally when coordinating async work.
Boundary: No DI semantics or business logic.
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import functools
from typing import Any
from typing import Callable

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'get_event_loop_safe',
    'to_thread',
]

# ============================================================================
# Types and Constants
# ============================================================================

_EVENT_LOOP_EXCEPTIONS = (AttributeError, RuntimeError)

# ============================================================================
# Public API
# ============================================================================


def get_event_loop_safe() -> asyncio.AbstractEventLoop:
    """Return running loop when available, falling back to get_event_loop."""
    try:
        return asyncio.get_running_loop()
    except _EVENT_LOOP_EXCEPTIONS:
        return asyncio.get_event_loop()


async def to_thread(func: Callable[..., Any], *args, **kwargs) -> Any:
    loop = get_event_loop_safe()
    bound = functools.partial(func, *args, **kwargs)
    return await loop.run_in_executor(None, bound)
