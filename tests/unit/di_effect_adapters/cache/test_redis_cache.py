"""Tests for the Redis cache and hybrid cache adapters."""

import importlib.util
import sys
import types
from typing import NoReturn

import pytest

import di_effect_adapters.cache.redis as redis_module
from di_effect_adapters.cache.hybrid_policy import HybridCacheMetrics
from di_effect_adapters.cache.hybrid_policy import HybridCachePolicy
from di_effect_adapters.cache.hybrid_policy import should_enable_hybrid_cache
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.core import optional_available
from di_effect_core.result.base import Result
from di_effect_core.runtime.cache import CacheInvalidator
from di_effect_core.runtime.cache import cached
from tests._namespace import TestNamespace
from tests._namespace import module_double

# ============================================================================
# Tests
# ============================================================================


def test_hybrid_cache_policy_blocks_low_qps() -> None:
    policy = HybridCachePolicy(min_qps=100.0, min_hit_rate=0.5, min_miss_latency_ms=1.0)
    metrics = HybridCacheMetrics(qps=20.0, hit_rate=0.9, miss_latency_ms=5.0)
    assert policy.should_enable(metrics) is False


def test_hybrid_cache_policy_blocks_low_hit_rate() -> None:
    policy = HybridCachePolicy(min_qps=10.0, min_hit_rate=0.9, min_miss_latency_ms=1.0)
    metrics = HybridCacheMetrics(qps=50.0, hit_rate=0.4, miss_latency_ms=5.0)
    assert policy.should_enable(metrics) is False


def test_hybrid_cache_policy_blocks_low_miss_latency() -> None:
    policy = HybridCachePolicy(min_qps=10.0, min_hit_rate=0.5, min_miss_latency_ms=5.0)
    metrics = HybridCacheMetrics(qps=50.0, hit_rate=0.8, miss_latency_ms=1.0)
    assert policy.should_enable(metrics) is False


def test_hybrid_cache_policy_requires_cross_process_reuse() -> None:
    policy = HybridCachePolicy(
        min_qps=10.0,
        min_hit_rate=0.5,
        min_miss_latency_ms=1.0,
        require_cross_process_reuse=True,
    )
    metrics = HybridCacheMetrics(
        qps=50.0, hit_rate=0.8, miss_latency_ms=5.0, cross_process_reuse=False
    )
    assert policy.should_enable(metrics) is False


def test_hybrid_cache_policy_allows_activation() -> None:
    metrics = HybridCacheMetrics(
        qps=500.0, hit_rate=0.9, miss_latency_ms=3.0, cross_process_reuse=True
    )
    assert should_enable_hybrid_cache(metrics) is True


def test_redis_cache_import_error(monkeypatch: pytest.MonkeyPatch) -> None:
    class MissingRedis:
        available = False

        @staticmethod
        def require(_feature: object = "") -> NoReturn:
            raise DependencyError("Package 'redis' not installed")

    monkeypatch.setattr(redis_module, "_AIREDIS", MissingRedis())
    with pytest.raises(DependencyError):
        redis_module.RedisCache()


def test_redis_module_import_success() -> None:
    fake_redis = module_double("redis")
    fake_asyncio = module_double("redis.asyncio")

    class DummyRedis:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

    fake_asyncio.Redis = DummyRedis
    original_redis = sys.modules.get("redis")
    original_asyncio = sys.modules.get("redis.asyncio")
    sys.modules["redis"] = fake_redis
    sys.modules["redis.asyncio"] = fake_asyncio

    try:
        spec = importlib.util.spec_from_file_location("redis_alt", redis_module.__file__)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        assert optional_available(module._AIREDIS) is True
    finally:
        if original_redis is None:
            sys.modules.pop("redis", None)
        else:
            sys.modules["redis"] = original_redis
        if original_asyncio is None:
            sys.modules.pop("redis.asyncio", None)
        else:
            sys.modules["redis.asyncio"] = original_asyncio
        sys.modules.pop("redis_alt", None)


def test_redis_cache_cached_rejects_sync(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyRedis:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

    class DummyRedisOptional:
        available = True
        Redis = DummyRedis

        def require(self, _feature: object) -> object:
            return self

    monkeypatch.setattr(redis_module, "_AIREDIS", DummyRedisOptional())

    cache = redis_module.RedisCache()

    @cache.cached()
    def compute(value: object) -> object:
        return value

    with pytest.raises(TypeError):
        compute(1)


@pytest.mark.asyncio
async def test_redis_cache_basic_operations(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyRedis:
        def __init__(self, *args: object, **kwargs: object) -> None:
            self.store = {}

        async def get(self, key: object) -> object:
            return self.store.get(key)

        async def set(self, key: object, value: object) -> None:
            self.store[key] = value

        async def setex(self, key: object, ttl: object, value: object) -> None:
            self.store[key] = value

        async def delete(self, *keys: object) -> None:
            for key in keys:
                self.store.pop(key, None)

        async def scan_iter(self, match: object = None) -> object:
            for key in list(self.store):
                yield key

        async def flushdb(self) -> None:
            self.store.clear()

    class DummyRedisOptional:
        available = True
        Redis = DummyRedis

        def require(self, _feature: object) -> object:
            return self

    monkeypatch.setattr(redis_module, "_AIREDIS", DummyRedisOptional())

    cache = redis_module.RedisCache()
    await cache.set("key", {"value": 1})
    assert await cache.get("key") == {"value": 1}
    await cache.delete("key")
    assert await cache.get("key") is None

    await cache.set("key", 3)
    await cache.clear()
    assert await cache.get("key") is None

    calls = {"count": 0}

    @cache.cached(ttl=1)
    async def compute(value: object) -> object:
        calls["count"] += 1
        return value + 1

    assert await compute(1) == 2
    assert await compute(1) == 2
    assert calls["count"] == 1


@pytest.mark.asyncio
async def test_hybrid_cache_l1_only(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(redis_module, "_AIREDIS", TestNamespace(available=False))
    cache = redis_module.HybridCache(l1_maxsize=2)

    await cache.set("a", 1)
    assert await cache.get("a") == 1
    await cache.delete("a")
    assert await cache.get("a") is None

    await cache.set("b", 2)
    await cache.clear()
    assert await cache.get("b") is None

    calls = {"count": 0}

    @cache.cached()
    async def compute(value: object) -> object:
        calls["count"] += 1
        return value + 1

    assert await compute(2) == 3
    assert await compute(2) == 3
    assert calls["count"] == 1


def test_hybrid_cache_cached_rejects_sync(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(redis_module, "_AIREDIS", TestNamespace(available=False))
    cache = redis_module.HybridCache(l1_maxsize=2)

    @cache.cached()
    def compute(value: object) -> object:
        return value

    with pytest.raises(TypeError):
        compute(1)


def test_cache_invalidator_branch_paths() -> None:
    invalidator = CacheInvalidator()

    @invalidator.register("users")
    @cached(maxsize=10, strategy="lru")
    def cached_user(value: object) -> object:
        return value

    @invalidator.register("users")
    def plain_user(value: object) -> object:
        return value

    assert len(invalidator.caches["users"]) == 1

    invalidator.invalidate("missing")
    invalidator.caches["users"].append(plain_user)
    invalidator.invalidate("users")
    invalidator.invalidate_all()


@pytest.mark.asyncio
async def test_hybrid_cache_with_l2(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyRedisCache:
        def __init__(self, *args: object, **kwargs: object) -> None:
            self.store = {}
            self.set_calls = []

        async def get(self, key: object) -> object:
            return self.store.get(key)

        async def set(self, key: object, value: object, ttl: object = None) -> None:
            self.set_calls.append(ttl)
            self.store[key] = value

        async def delete(self, *keys: object) -> None:
            for key in keys:
                self.store.pop(key, None)

        async def scan_iter(self, match: object = None) -> object:
            for key in list(self.store):
                yield key

        async def clear(self) -> None:
            self.store.clear()

        async def ttl(self, key: object) -> int | None:
            return None if key in self.store else 0

    monkeypatch.setattr(redis_module, "_AIREDIS", TestNamespace(available=True))
    monkeypatch.setattr(redis_module, "RedisCache", DummyRedisCache)

    cache = redis_module.HybridCache(l1_maxsize=2)
    await cache.l2_cache.set("k1", "v1", None)
    assert await cache.get("k1") == "v1"
    assert "k1" in cache.l1_cache

    await cache.set("k2", "v2", ttl=5)
    assert "k2" in cache.l1_cache
    assert await cache.l2_cache.get("k2") == "v2"
    assert cache.l2_cache.set_calls[-1] == 5

    await cache.delete("missing")

    await cache.delete("k2")
    assert await cache.get("k2") is None
    assert "k2" not in cache.l1_cache

    await cache.set("k3", "v3")
    await cache.clear()
    assert await cache.get("k3") is None


@pytest.mark.asyncio
async def test_hybrid_cache_cached_skips_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(redis_module, "_AIREDIS", TestNamespace(available=False))
    cache = redis_module.HybridCache(l1_maxsize=2)
    calls = {"count": 0}

    @cache.cached(cache_errors=False)
    async def fail(value: object) -> object:
        calls["count"] += 1
        return Result.failure(ValueError("boom"))

    await fail(1)
    await fail(1)
    assert calls["count"] == 2


@pytest.mark.asyncio
async def test_redis_cache_cached_skips_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyRedis:
        def __init__(self, *args: object, **kwargs: object) -> None:
            self.store = {}

        async def get(self, key: object) -> object:
            return self.store.get(key)

        async def set(self, key: object, value: object) -> None:
            self.store[key] = value

        async def setex(self, key: object, ttl: object, value: object) -> None:
            self.store[key] = value

        async def delete(self, *keys: object) -> None:
            for key in keys:
                self.store.pop(key, None)

        async def scan_iter(self, match: object = None) -> object:
            for key in list(self.store):
                yield key

        async def flushdb(self) -> None:
            self.store.clear()

    class DummyRedisOptional:
        available = True
        Redis = DummyRedis

        def require(self, _feature: object) -> object:
            return self

    monkeypatch.setattr(redis_module, "_AIREDIS", DummyRedisOptional())

    cache = redis_module.RedisCache()
    calls = {"count": 0}

    @cache.cached(cache_errors=False)
    async def fail(value: object) -> object:
        calls["count"] += 1
        return Result.failure(ValueError("boom"))

    await fail(1)
    await fail(1)
    assert calls["count"] == 2


@pytest.mark.asyncio
async def test_hybrid_cache_l1_expires_after_ttl(monkeypatch: pytest.MonkeyPatch) -> None:
    now = [100.0]
    monkeypatch.setattr(redis_module, "_AIREDIS", TestNamespace(available=False))
    monkeypatch.setattr(
        redis_module,
        "time",
        types.SimpleNamespace(monotonic=lambda: now[0]),
        raising=False,
    )
    cache = redis_module.HybridCache(l1_maxsize=4)

    await cache.set("k", "v", ttl=5)
    now[0] = 104.0
    assert await cache.get("k") == "v"
    now[0] = 106.0
    assert await cache.get("k") is None


@pytest.mark.asyncio
async def test_hybrid_cache_l2_hit_copies_remaining_ttl_into_l1(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = [100.0]
    monkeypatch.setattr(
        redis_module,
        "time",
        types.SimpleNamespace(monotonic=lambda: now[0]),
        raising=False,
    )

    class DummyRedisCache:
        def __init__(self, *args: object, **kwargs: object) -> None:
            self.store = {"k1": "v1"}

        async def get(self, key: object) -> object:
            return self.store.get(key)

        async def set(self, key: object, value: object, ttl: object = None) -> None:
            self.store[key] = value

        async def delete(self, *keys: object) -> None:
            for key in keys:
                self.store.pop(key, None)

        async def scan_iter(self, match: object = None) -> object:
            for key in list(self.store):
                yield key

        async def clear(self) -> None:
            self.store.clear()

        async def ttl(self, key: object) -> int | None:
            return 3 if key in self.store else 0

    monkeypatch.setattr(redis_module, "_AIREDIS", TestNamespace(available=True))
    monkeypatch.setattr(redis_module, "RedisCache", DummyRedisCache)

    cache = redis_module.HybridCache(l1_maxsize=2)
    assert await cache.get("k1") == "v1"
    cache.l2_cache.store.clear()
    now[0] = 102.0
    assert await cache.get("k1") == "v1"
    now[0] = 104.0
    assert await cache.get("k1") is None
