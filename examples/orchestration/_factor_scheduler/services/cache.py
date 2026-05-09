"""Cache service for the factor scheduler example."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_core.result.base import Result
from di_effect_core.result.outcomes import Failure
from di_effect_core.result.outcomes import Success
from examples._runtime.output import example_output

# ============================================================================
# Public API
# ============================================================================


class CacheService:
    """Redis cache service for intermediate results.

    Caches calculated factors to avoid redundant computation.
    """

    def __init__(self) -> None:
        """Initialize cache service."""
        self._cache: Dict[str, object] = {}
        example_output('di-effect.examples.factor_scheduler').info(
            '[CacheService] Initialized in-memory cache'
        )

    def get(self, key: str) -> Result[str, object]:
        """Get value from cache.

        Inputs:
            key (str): Cache key (e.g., 'factor:momentum_20d:2024-01-15').

        Result:
            Result[str, object]: Cached value or cache miss error.
        """
        if key in self._cache:
            example_output('di-effect.examples.factor_scheduler').info(
                '[CacheService] Cache HIT: {key}', key=key
            )
            return Success(value=self._cache[key])
        example_output('di-effect.examples.factor_scheduler').info(
            '[CacheService] Cache MISS: {key}', key=key
        )
        return Failure(error='cache_miss')

    def set(self, key: str, value: object, ttl_seconds: int = 3600) -> Result[str, None]:
        """Set value in cache with TTL.

        Inputs:
            key (str): Cache key.
            value (object): Value to cache.
            ttl_seconds (int): Time-to-live in seconds.

        Result:
            Result[str, None]: Success when the value is stored.
        """
        self._cache[key] = value
        example_output('di-effect.examples.factor_scheduler').info(
            '[CacheService] Cache SET: {key} (TTL: {ttl}s)', key=key, ttl=ttl_seconds
        )
        return Success(value=None)
