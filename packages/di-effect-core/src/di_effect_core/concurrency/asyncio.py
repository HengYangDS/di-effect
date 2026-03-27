"""Async coordination utilities for core runtime.

Responsibility: Async execution and thread-bridge helpers for consistent behavior.
Usage: Use internally when coordinating async work.
Boundary: No DI semantics or business logic.
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import contextvars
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
    """Return an event loop suitable for the current context.

    Returns:
        asyncio.AbstractEventLoop: Running event loop when available, otherwise a loop from get_event_loop.

    Notes:
        This keeps compatibility across asyncio versions and contexts.
    """
    try:
        return asyncio.get_running_loop()
    except _EVENT_LOOP_EXCEPTIONS:
        return asyncio.get_event_loop()


async def to_thread(func: Callable[..., Any], *args, **kwargs) -> Any:
    """Run a sync callable in the default executor.

    Args:
        func (Callable[..., Any]): Callable to execute in the thread pool.
        *args: Positional arguments for the callable.
        **kwargs: Keyword arguments for the callable.

    Returns:
        Any: Result of the callable.

    Notes:
        Uses the current event loop executor for backward-compatible threading.
    """
    loop = get_event_loop_safe()
    bound = functools.partial(func, *args, **kwargs)
    context = contextvars.copy_context()
    return await loop.run_in_executor(None, context.run, bound)
