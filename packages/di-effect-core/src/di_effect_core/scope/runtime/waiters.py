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
# Public API
# ============================================================================


def create_waiter() -> asyncio.Future:
    """Create a new asyncio Future for in-flight resolution tracking."""
    return get_event_loop_safe().create_future()


def fail_waiter(waiter: asyncio.Future, exc: BaseException) -> None:
    """Resolve a waiter with failure or cancellation."""
    if waiter.done():
        return
    if isinstance(exc, asyncio.CancelledError):
        waiter.cancel()
        return
    waiter.set_exception(exc)
    with suppress(asyncio.CancelledError):
        waiter.exception()
