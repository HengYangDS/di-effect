"""Plan cache helpers for compiled plans.

Responsibility: Cache compiled injector plans for reuse so reuse stays efficient.
Usage: Use within injector planning workflows.
Boundary: No compilation or execution.
"""

# ============================================================================
# Imports
# ============================================================================

import threading
import time
from typing import Callable
from typing import List
from typing import Optional
from typing import cast

import di_effect_compat.attrs as attrs  # noqa: PLR0402
from di_effect_compat.cachetools import LRUCache
from di_effect_core.compiler.core import ExecutionPlan
from di_effect_core.exceptions.contract import ContractError

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'PLAN_CACHE_SNAPSHOT_SCHEMA_VERSION',
    'PlanCacheStats',
    'get_plan_cache',
    'normalize_plan_cache_policy',
]

# ============================================================================
# Types and Constants
# ============================================================================

PLAN_CACHE_SNAPSHOT_SCHEMA_VERSION = 1
_PLAN_CACHE_POLICIES = frozenset(['valid', 'compatible'])

# ============================================================================
# Public API
# ============================================================================


@attrs.frozen
class PlanCacheStats:
    """Compiled plan cache metrics.

    Attributes:
        hits (int): Number of cache hits.
        misses (int): Number of cache misses.
        evictions (int): Number of evicted cache entries.
        size (int): Current cache size.
        maxsize (int): Configured maximum cache size.
    """

    hits: int
    misses: int
    evictions: int
    size: int
    maxsize: int

    def to_dict(self) -> dict:
        """Serialize cache statistics to a dictionary.

        Returns:
            dict: Snapshot of cache metrics.
        """
        return {
            'hits': self.hits,
            'misses': self.misses,
            'evictions': self.evictions,
            'size': self.size,
            'maxsize': self.maxsize,
        }


def normalize_plan_cache_policy(value: object) -> str:
    """Normalize the plan cache policy value.

    Args:
        value (object): Policy value to normalize.

    Returns:
        str: Normalized policy string.

    Raises:
        ValueError: If the policy is not supported.
    """
    if value is None:
        return 'valid'
    policy = value.strip().lower() if isinstance(value, str) else str(value).strip().lower()
    if not policy:
        return 'valid'
    if policy not in _PLAN_CACHE_POLICIES:
        raise ValueError(f'plan_cache_policy must be one of: {", ".join(_PLAN_CACHE_POLICIES)}')
    return policy


def get_plan_cache(*, maxsize: int, share: bool) -> '_PlanCache':
    """Return a plan cache instance based on sharing policy.

    Args:
        maxsize (int): Maximum entries for the cache.
        share (bool): Whether to reuse the global cache instance.

    Returns:
        _PlanCache: Plan cache instance.

    Raises:
        ContractError: If the shared cache already exists with a different size.
    """
    if not share:
        return _PlanCache(maxsize=maxsize)
    cache = _PLAN_CACHE_STATE.cache
    if cache is None:
        cache = _PlanCache(maxsize=maxsize)
        _PLAN_CACHE_STATE.cache = cache
        _PLAN_CACHE_STATE.maxsize = maxsize
        return cache
    if maxsize != _PLAN_CACHE_STATE.maxsize:
        raise ContractError('Plan cache already initialized with different maxsize')
    return cache


# ============================================================================
# Private Helpers
# ============================================================================


@attrs.define(slots=True)
class _PlanCacheEntry:
    plan: ExecutionPlan
    compile_ms: float
    compiled_at: float
    last_used_at: Optional[float]
    uses: int = 0


@attrs.define(slots=True)
class _PlanCache:
    maxsize: int
    _cache: LRUCache = attrs.field(init=False, repr=False)
    _lock: threading.Lock = attrs.field(factory=threading.Lock, repr=False)
    _hits: int = 0
    _misses: int = 0
    _evictions: int = 0

    def __attrs_post_init__(self) -> None:
        self._cache = LRUCache(maxsize=self.maxsize)

    def get(self, key: object) -> Optional[_PlanCacheEntry]:
        """Return cached entry and update hit metrics.

        Args:
            key (object): Cache key to look up.

        Returns:
            Optional[_PlanCacheEntry]: Cached entry or None.
        """
        with self._lock:
            if key in self._cache:
                self._hits += 1
                entry = cast(_PlanCacheEntry, self._cache[key])
                entry.last_used_at = time.time()
                entry.uses += 1
                return entry
            self._misses += 1
            return None

    def put(self, key: object, entry: _PlanCacheEntry) -> None:
        """Store a cache entry and track evictions.

        Args:
            key (object): Cache key to store.
            entry (_PlanCacheEntry): Cache entry payload.
        """
        with self._lock:
            if key not in self._cache and len(self._cache) >= self.maxsize:
                self._evictions += 1
            self._cache[key] = entry

    def stats(self) -> PlanCacheStats:
        """Return cache statistics snapshot.

        Returns:
            PlanCacheStats: Snapshot of cache metrics.
        """
        with self._lock:
            return PlanCacheStats(
                hits=self._hits,
                misses=self._misses,
                evictions=self._evictions,
                size=len(self._cache),
                maxsize=self.maxsize,
            )

    def clear(self) -> None:
        """Clear the cache and reset counters."""
        with self._lock:
            self._cache.clear()
            self._hits = 0
            self._misses = 0
            self._evictions = 0

    def entries(self) -> List[_PlanCacheEntry]:
        """Return a list of cached entries.

        Returns:
            List[_PlanCacheEntry]: Cached entries snapshot.
        """
        with self._lock:
            return list(self._cache.values())

    def prune(self, predicate: Callable[[_PlanCacheEntry], bool]) -> List[_PlanCacheEntry]:
        """Remove entries matching predicate and return them.

        Args:
            predicate (Callable[[_PlanCacheEntry], bool]): Predicate to select entries.

        Returns:
            List[_PlanCacheEntry]: Pruned entries.
        """
        with self._lock:
            removed: List[_PlanCacheEntry] = []
            for key, entry in list(self._cache.items()):
                if predicate(entry):
                    removed.append(entry)
                    del self._cache[key]
            return removed


class _PlanCacheState:
    __slots__ = ('cache', 'maxsize')

    def __init__(self) -> None:
        self.cache: Optional[_PlanCache] = None
        self.maxsize: Optional[int] = None


# ============================================================================
# Module State
# ============================================================================

_PLAN_CACHE_STATE = _PlanCacheState()
