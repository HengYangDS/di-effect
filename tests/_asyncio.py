"""Asyncio helpers for tests."""

# ============================================================================
# Imports
# ============================================================================

import asyncio
from typing import Awaitable
from typing import TypeVar

# ============================================================================
# Type Vars
# ============================================================================

T = TypeVar('T')

# ============================================================================
# Exports
# ============================================================================

__all__ = ['run_async']

# ============================================================================
# Public API
# ============================================================================


def run_async(awaitable: Awaitable[T]) -> T:
    """Run one awaitable across Python 3.6+."""
    if hasattr(asyncio, 'run'):
        return asyncio.run(awaitable)
    loop = asyncio.new_event_loop()
    try:
        asyncio.set_event_loop(loop)
        return loop.run_until_complete(awaitable)
    finally:
        loop.close()
        asyncio.set_event_loop(None)
