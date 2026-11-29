"""Async scope waiter helpers.

Responsibility: create and fail waiter futures for concurrent scope population.
Usage: import when async singleton or scoped caches coordinate concurrent creators.
Boundary: waiter lifecycle only; no cache mutation or scope access logic.
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
from contextlib import suppress

from di_effect_core.concurrency.asyncio import get_event_loop_safe

# ============================================================================
# Types and Constants
# ============================================================================

CREATOR_CANCELLED = object()
"""The value a waiter receives when its creator was cancelled: the waiting caller tries again."""

# ============================================================================
# Public API
# ============================================================================


def create_waiter() -> asyncio.Future:
    """Create a new asyncio Future for in-flight resolution tracking."""
    return get_event_loop_safe().create_future()


def fail_waiter(waiter: asyncio.Future, exc: BaseException) -> None:
    """Resolve a waiter with its creator's failure; a cancelled creator's waiters try again."""
    if waiter.done():
        return
    if isinstance(exc, asyncio.CancelledError):
        waiter.set_result(CREATOR_CANCELLED)
        return
    waiter.set_exception(exc)
    with suppress(asyncio.CancelledError):
        waiter.exception()
