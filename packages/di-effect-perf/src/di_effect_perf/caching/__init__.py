"""Caching extension for effect system.

Features:
    - Multiple strategies: LRU, LFU, TTL
    - In-memory caching (local)
    - Redis caching (distributed)
    - Hybrid caching (L1 memory + L2 Redis)
    - Effect-aware caching (cache Right, not Left)
    - Cache invalidation

Notes:
    - Redis caching targets the Redis protocol; Dragonfly is compatible when you
      stay within core Redis commands.

Example:
    >>> from di_effect_perf.caching.memory import cached
    >>> from di_effect_perf.caching.redis import RedisCache
    >>> from di_effect_perf.caching.hybrid import HybridCache
    >>>
    >>> # In-memory caching
    >>> @cached(maxsize=128, strategy='lru')
    ... @fx.effect
    ... async def fetch_user(user_id: int, *, db):
    ...     return await db.query('SELECT * FROM users WHERE id = ?', user_id)
    >>>
    >>> # Redis caching (distributed)
    >>> redis_cache = RedisCache(host='localhost')
    >>> @redis_cache.cached(ttl=300)
    ... async def fetch_data():
    ...     return expensive_query()
    >>>
    >>> # Hybrid caching (L1 + L2)
    >>> hybrid_cache = HybridCache(l1_maxsize=128, l2_host='localhost')
    >>> @hybrid_cache.cached(ttl=300)
    ... async def fetch_price():
    ...     return expensive_computation()
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = []
