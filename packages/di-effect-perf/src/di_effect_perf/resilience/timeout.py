"""Timeout support for async effects.

Add timeout protection to async operations.

Example:
    >>> @with_timeout(5.0)
    ... @fx.effect
    ... async def fetch_data(url: str, *, http_client):
    ...     return await http_client.get(url)
"""

# ============================================================================
# Imports
# ============================================================================

import asyncio
from typing import Callable

from di_effect_core.wrapping import wraps_async_only

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'with_timeout',
]

# ============================================================================
# Public API
# ============================================================================


# Timeout decorator


def with_timeout(seconds: float) -> Callable:
    """Add timeout to async effect.

    Args:
        seconds: Timeout in seconds

    Returns:
        Decorator function

    Example:
        @with_timeout(5.0)
        @fx.effect
        async def fetch_data(url: str, *, http_client):
            return await http_client.get(url)
    """

    def decorator(func: Callable) -> Callable:
        async def async_handler(*args, **kwargs):
            try:
                return await asyncio.wait_for(func(*args, **kwargs), timeout=seconds)
            except asyncio.TimeoutError as exc:
                raise TimeoutError(f'Operation timed out after {seconds} seconds') from exc

        return wraps_async_only(
            func,
            async_handler=async_handler,
            feature='perf.timeout',
        )

    return decorator
