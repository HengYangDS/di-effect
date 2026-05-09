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

from cachetools import LRUCache

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.injector.plan_cache.models import PlanCacheEntry
from di_effect_core.injector.plan_cache.models import PlanCacheStats

# ============================================================================
# Types and Constants
# ============================================================================

PLAN_CACHE_SNAPSHOT_SCHEMA_VERSION = 1
_PLAN_CACHE_POLICIES = frozenset(['valid', 'compatible'])

# ============================================================================
# Public API
# ============================================================================


def normalize_plan_cache_policy(value: object) -> str:
    """Normalize the plan cache policy value."""
    if value is None:
        return 'valid'
    policy = value.strip().lower() if isinstance(value, str) else str(value).strip().lower()
    if not policy:
        return 'valid'
    if policy not in _PLAN_CACHE_POLICIES:
        raise ValueError(f'plan_cache_policy must be one of: {", ".join(_PLAN_CACHE_POLICIES)}')
    return policy


def get_plan_cache(*, maxsize: int, share: bool) -> 'PlanCache':
    """Return a plan cache instance based on sharing policy."""
    if not share:
        return PlanCache(maxsize=maxsize)
    cache = _PLAN_CACHE_STATE.cache
    if cache is None:
        cache = PlanCache(maxsize=maxsize)
        _PLAN_CACHE_STATE.cache = cache
        _PLAN_CACHE_STATE.maxsize = maxsize
        return cache
    if maxsize != _PLAN_CACHE_STATE.maxsize:
        raise ContractError('Plan cache already initialized with different maxsize')
    return cache


@attrs.define(slots=True)
class PlanCache:
    """In-memory LRU cache for compiled injector plans."""

    maxsize: int
    _cache: LRUCache = attrs.field(init=False, repr=False)
    _lock: threading.Lock = attrs.field(factory=threading.Lock, repr=False)
    _hits: int = 0
    _misses: int = 0
    _evictions: int = 0

    def __attrs_post_init__(self) -> None:
        """Initialize the backing LRU cache after attrs construction."""
        self._cache = LRUCache(maxsize=self.maxsize)

    def get(self, key: object) -> Optional[PlanCacheEntry]:
        """Return cached entry and update hit metrics."""
        with self._lock:
            if key in self._cache:
                self._hits += 1
                entry = cast(PlanCacheEntry, self._cache[key])
                entry.last_used_at = time.time()
                entry.uses += 1
                return entry
            self._misses += 1
            return None

    def put(self, key: object, entry: PlanCacheEntry) -> None:
        """Store a cache entry and track evictions."""
        with self._lock:
            if key not in self._cache and len(self._cache) >= self.maxsize:
                self._evictions += 1
            self._cache[key] = entry

    def stats(self) -> PlanCacheStats:
        """Return cache statistics snapshot."""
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

    def entries(self) -> List[PlanCacheEntry]:
        """Return a list of cached entries."""
        with self._lock:
            return list(self._cache.values())

    def prune(self, predicate: Callable[[PlanCacheEntry], bool]) -> List[PlanCacheEntry]:
        """Remove entries matching predicate and return them."""
        with self._lock:
            removed: List[PlanCacheEntry] = []
            for key, entry in list(self._cache.items()):
                if predicate(entry):
                    removed.append(entry)
                    del self._cache[key]
            return removed


# ============================================================================
# Private Helpers
# ============================================================================


class _PlanCacheState:
    __slots__ = ('cache', 'maxsize')

    def __init__(self) -> None:
        self.cache: Optional[PlanCache] = None
        self.maxsize: Optional[int] = None


# ============================================================================
# Module State
# ============================================================================

_PLAN_CACHE_STATE = _PlanCacheState()
