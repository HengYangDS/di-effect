"""Bulkhead pattern for resource isolation.

Responsibility: Limit concurrent executions via bulkhead pattern.
Usage: Use to bound concurrent access to shared resources.
Boundary: No retry or timeout logic.
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
import threading
import weakref
from typing import Callable
from typing import cast

from di_effect_core.runtime.wrapping import wraps_async_or_sync
from di_effect_core.runtime.async_.loop_resources import get_loop_resource

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'bulkhead',
]

# ============================================================================
# Public API
# ============================================================================


def bulkhead(max_concurrent: int) -> Callable:
    """Limit concurrent executions (bulkhead pattern).

    Args:
        max_concurrent (int): Maximum concurrent executions.

    Returns:
        Callable: Decorator function.

    Example:
        @bulkhead(max_concurrent=10)
        async def fetch_data(url: str, *, http_client):
            return await http_client.get(url)
    """
    # Separate semaphores for sync/async (async is loop-scoped).
    sync_semaphore = threading.Semaphore(max_concurrent)
    async_semaphores = weakref.WeakKeyDictionary()
    async_semaphores_lock = threading.Lock()

    def get_async_semaphore() -> asyncio.Semaphore:
        return cast(
            asyncio.Semaphore,
            get_loop_resource(
                async_semaphores,
                async_semaphores_lock,
                lambda: asyncio.Semaphore(max_concurrent),
            ),
        )

    def decorator(func: Callable) -> Callable:
        async def async_handler(*args, **kwargs):
            async with get_async_semaphore():
                return await func(*args, **kwargs)

        def sync_handler(*args, **kwargs):
            with sync_semaphore:
                return func(*args, **kwargs)

        return wraps_async_or_sync(
            func,
            async_handler=async_handler,
            sync_handler=sync_handler,
            feature='perf.bulkhead',
        )

    return decorator
