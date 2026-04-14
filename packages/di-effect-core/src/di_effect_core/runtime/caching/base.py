"""Shared cache base classes.

Responsibility: Define cache base contracts and shared behaviors.
Usage: Subclass when implementing new cache backends.
Boundary: No backend-specific logic.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Callable
from typing import Optional

from di_effect_core.runtime.caching.kernel import _resolve_cached_checker
from di_effect_core.runtime.caching.kernel import build_async_cache_decorator
from di_effect_core.runtime.caching.kernel import is_cache_hit_not_none

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'AsyncCacheBase',
]

# ============================================================================
# Public API
# ============================================================================


class AsyncCacheBase:
    """Async cache base with a shared cached() implementation.

    Attributes:
        cache_feature (str): Stored cache feature.
    """

    cache_feature: str = 'perf.cached_async'

    @staticmethod
    def cache_is_cached(value: Any) -> bool:
        """Return True when the value represents a cache hit.

        Args:
            value (Any): Input value.

        Returns:
            bool: Computed result.
        """
        return is_cache_hit_not_none(value)

    async def get(self, key: str) -> Optional[Any]:
        """Fetch a cached value by key.

        Args:
            key (str): Lookup key.

        Returns:
            Optional[Any]: Computed result.

        Raises:
            NotImplementedError: Raised when the operation fails.
        """
        raise NotImplementedError

    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Store a cached value by key.

        Args:
            key (str): Lookup key.
            value (Any): Input value.
            ttl (Optional[int]): Input ttl.

        Raises:
            NotImplementedError: Raised when the operation fails.
        """
        raise NotImplementedError

    def cached(
        self,
        ttl: Optional[int] = None,
        key_func: Optional[Callable] = None,
        cache_errors: bool = False,
        *,
        is_cached: Optional[Callable[[Any], bool]] = None,
    ) -> Callable:
        """Cache decorator using this cache backend.

        Args:
            ttl (Optional[int]): Input ttl.
            key_func (Optional[Callable]): Input key func.
            cache_errors (bool): Input cache errors.
            is_cached (Optional[Callable[[Any], bool]]): Input is cached.

        Returns:
            Callable: Computed result.
        """

        def decorator(func: Callable) -> Callable:
            async def _set(cache_key: str, value: Any) -> None:
                await self.set(cache_key, value, ttl)

            return build_async_cache_decorator(
                func,
                key_func=key_func,
                getter=self.get,
                setter=_set,
                cache_errors=cache_errors,
                feature=self.cache_feature,
                is_cached=_resolve_cached_checker(is_cached or self.cache_is_cached),
            )

        return decorator
