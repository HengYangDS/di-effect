"""Tests for di_effect_core.runtime.caching utilities."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys
import types

import pytest

import di_effect_core.runtime.caching.hybrid as hybrid_module
import di_effect_core.runtime.caching.kernel as kernel_module
import di_effect_core.runtime.caching.redis as redis_module
from di_effect_core.exceptions.optional import DependencyError
from di_effect_core.optional.core import optional_available
from di_effect_core.result.base import Result
from di_effect_core.runtime.caching.kernel import _serialize_arg
from di_effect_core.runtime.caching.kernel import _should_cache_result
from di_effect_core.runtime.caching.kernel import make_cache_key
from di_effect_core.runtime.caching.memory import CacheInvalidator
from di_effect_core.runtime.caching.memory import cached
from di_effect_core.runtime.caching.memory import memoize

# ============================================================================
# Helpers
# ============================================================================


class _BadPickle:
    def __getstate__(self):
        raise TypeError('nope')


# ============================================================================
# Tests
# ============================================================================


def test_make_cache_key_and_serialize_fallback():
    def fn(value):
        return value

    key1 = make_cache_key(fn, (1, 'a'), {'b': True})
    key2 = make_cache_key(fn, (1, 'a'), {'b': True})
    key3 = make_cache_key(fn, (2,), {})
    assert key1 == key2
    assert key1 != key3

    assert _serialize_arg(_BadPickle()) == '_BadPickle'


def test_is_result_instance_handles_exception(monkeypatch):
    class BadMeta(type):
        def __instancecheck__(cls, instance):
            raise RuntimeError('boom')

    class BadResult(metaclass=BadMeta):
        pass

    monkeypatch.setattr(kernel_module, 'Result', BadResult)
    assert kernel_module._is_result_instance(object()) is False


def test_build_sync_cached_wrapper_with_feature():
    calls = {'count': 0}
    cache = {}

    def getter(key):
        return cache.get(key, kernel_module._MISSING)

    def setter(key, value):
        cache[key] = value

    def add(value):
        calls['count'] += 1
        return value + 1

    wrapper = kernel_module.build_sync_cached_wrapper(
        add,
        kernel_module.make_cache_key,
        getter,
        setter,
        cache_errors=False,
        feature='perf.test',
    )

    assert wrapper(1) == 2
    assert wrapper(1) == 2
    assert calls['count'] == 1


def test_should_cache_result_right_like():
    class Rightish:
        def __init__(self, is_right):
            self.is_right = is_right

    assert _should_cache_result(Rightish(True), cache_errors=False) is True
    assert _should_cache_result(Rightish(False), cache_errors=False) is False
    assert _should_cache_result(Rightish(False), cache_errors=True) is True


def test_cached_sync_and_error_behavior():
    calls = {'count': 0}

    @cached(maxsize=10, strategy='lru')
    def add(value):
        calls['count'] += 1
        return value + 1

    assert add(1) == 2
    assert add(1) == 2
    assert calls['count'] == 1
    info = add.cache_info()
    assert info['size'] == 1
    assert info['strategy'] == 'lru'

    error_calls = {'count': 0}

    @cached(maxsize=10, strategy='lru', cache_errors=False)
    def fail_once(value):
        error_calls['count'] += 1
        return Result.failure(ValueError('boom'))

    fail_once(1)
    fail_once(1)
    assert error_calls['count'] == 2

    cached_errors = {'count': 0}

    @cached(maxsize=10, strategy='lru', cache_errors=True)
    def fail_cached(value):
        cached_errors['count'] += 1
        return Result.failure(ValueError('boom'))

    fail_cached(1)
    fail_cached(1)
    assert cached_errors['count'] == 1


@pytest.mark.asyncio
async def test_cached_async_and_invalidation():
    calls = {'count': 0}

    @cached(maxsize=10, strategy='ttl', ttl=1.0)
    async def add_async(value):
        calls['count'] += 1
        return value + 1

    assert await add_async(1) == 2
    assert await add_async(1) == 2
    assert calls['count'] == 1
    async_info = add_async.cache_info()
    assert async_info['size'] == 1
    assert async_info['strategy'] == 'ttl'

    invalidator = CacheInvalidator()
    cache_calls = {'count': 0}

    @invalidator.register('users')
    @cached(maxsize=10, strategy='lru')
    def cached_user(value):
        cache_calls['count'] += 1
        return value

    cached_user(1)
    cached_user(1)
    assert cache_calls['count'] == 1

    invalidator.invalidate('users')
    cached_user(1)
    assert cache_calls['count'] == 2


def test_memoize_and_unknown_strategy():
    calls = {'count': 0}

    @memoize
    def compute(value):
        calls['count'] += 1
        return value * 2

    assert compute(2) == 4
    assert compute(2) == 4
    assert calls['count'] == 1

    with pytest.raises(ValueError):
        cached(strategy='unknown')


@pytest.mark.asyncio
async def test_cached_async_skips_failure_results():
    calls = {'count': 0}

    @cached(maxsize=10, strategy='lru', cache_errors=False)
    async def fail_async(value):
        calls['count'] += 1
        return Result.failure(ValueError('boom'))

    await fail_async(1)
    await fail_async(1)
    assert calls['count'] == 2


def test_cached_lfu_and_ttl_default():
    calls = {'count': 0}

    @cached(maxsize=5, strategy='lfu')
    def compute(value):
        calls['count'] += 1
        return value + 1

    assert compute(1) == 2
    assert compute(1) == 2
    assert calls['count'] == 1

    ttl_calls = {'count': 0}

    @cached(maxsize=5, strategy='ttl')
    def compute_ttl(value):
        ttl_calls['count'] += 1
        return value + 1

    assert compute_ttl(1) == 2
    assert compute_ttl(1) == 2
    assert ttl_calls['count'] == 1


def test_redis_cache_import_error(monkeypatch):
    class MissingRedis:
        available = False

        @staticmethod
        def require(_feature=''):
            raise DependencyError("Package 'redis' not installed")

    monkeypatch.setattr(redis_module, '_AIREDIS', MissingRedis())
    with pytest.raises(DependencyError):
        redis_module.RedisCache()


def test_redis_module_import_success():
    fake_redis = types.ModuleType('redis')
    fake_asyncio = types.ModuleType('redis.asyncio')

    class DummyRedis:
        def __init__(self, *args, **kwargs):
            pass

    fake_asyncio.Redis = DummyRedis
    original_redis = sys.modules.get('redis')
    original_asyncio = sys.modules.get('redis.asyncio')
    sys.modules['redis'] = fake_redis
    sys.modules['redis.asyncio'] = fake_asyncio

    try:
        spec = importlib.util.spec_from_file_location('redis_alt', redis_module.__file__)
        module = importlib.util.module_from_spec(spec)
        assert spec.loader is not None
        spec.loader.exec_module(module)
        assert optional_available(module._AIREDIS) is True
    finally:
        if original_redis is None:
            sys.modules.pop('redis', None)
        else:
            sys.modules['redis'] = original_redis
        if original_asyncio is None:
            sys.modules.pop('redis.asyncio', None)
        else:
            sys.modules['redis.asyncio'] = original_asyncio
        sys.modules.pop('redis_alt', None)


def test_redis_cache_cached_rejects_sync(monkeypatch):
    class DummyRedis:
        def __init__(self, *args, **kwargs):
            pass

    class DummyRedisOptional:
        available = True
        Redis = DummyRedis

        def require(self, _feature):
            return self

    monkeypatch.setattr(redis_module, '_AIREDIS', DummyRedisOptional())

    cache = redis_module.RedisCache()

    @cache.cached()
    def compute(value):
        return value

    with pytest.raises(TypeError):
        compute(1)


@pytest.mark.asyncio
async def test_redis_cache_basic_operations(monkeypatch):
    class DummyRedis:
        def __init__(self, *args, **kwargs):
            self.store = {}

        async def get(self, key):
            return self.store.get(key)

        async def set(self, key, value):
            self.store[key] = value

        async def setex(self, key, ttl, value):
            self.store[key] = value

        async def delete(self, key):
            self.store.pop(key, None)

        async def flushdb(self):
            self.store.clear()

    class DummyRedisOptional:
        available = True
        Redis = DummyRedis

        def require(self, _feature):
            return self

    monkeypatch.setattr(redis_module, '_AIREDIS', DummyRedisOptional())

    cache = redis_module.RedisCache()
    await cache.set('key', {'value': 1})
    assert await cache.get('key') == {'value': 1}
    await cache.delete('key')
    assert await cache.get('key') is None

    await cache.set('key', 3)
    await cache.clear()
    assert await cache.get('key') is None

    calls = {'count': 0}

    @cache.cached(ttl=1)
    async def compute(value):
        calls['count'] += 1
        return value + 1

    assert await compute(1) == 2
    assert await compute(1) == 2
    assert calls['count'] == 1


@pytest.mark.asyncio
async def test_hybrid_cache_l1_only(monkeypatch):
    monkeypatch.setattr(hybrid_module, '_AIREDIS', types.SimpleNamespace(available=False))
    cache = hybrid_module.HybridCache(l1_maxsize=2)

    await cache.set('a', 1)
    assert await cache.get('a') == 1
    await cache.delete('a')
    assert await cache.get('a') is None

    await cache.set('b', 2)
    await cache.clear()
    assert await cache.get('b') is None

    calls = {'count': 0}

    @cache.cached()
    async def compute(value):
        calls['count'] += 1
        return value + 1

    assert await compute(2) == 3
    assert await compute(2) == 3
    assert calls['count'] == 1


def test_hybrid_cache_cached_rejects_sync(monkeypatch):
    monkeypatch.setattr(hybrid_module, '_AIREDIS', types.SimpleNamespace(available=False))
    cache = hybrid_module.HybridCache(l1_maxsize=2)

    @cache.cached()
    def compute(value):
        return value

    with pytest.raises(TypeError):
        compute(1)


def test_cache_invalidator_branch_paths():
    invalidator = CacheInvalidator()

    @invalidator.register('users')
    @cached(maxsize=10, strategy='lru')
    def cached_user(value):
        return value

    @invalidator.register('users')
    def plain_user(value):
        return value

    assert len(invalidator.caches['users']) == 1

    invalidator.invalidate('missing')
    invalidator.caches['users'].append(plain_user)
    invalidator.invalidate('users')
    invalidator.invalidate_all()


@pytest.mark.asyncio
async def test_hybrid_cache_with_l2(monkeypatch):
    class DummyRedisCache:
        def __init__(self, *args, **kwargs):
            self.store = {}
            self.set_calls = []

        async def get(self, key):
            return self.store.get(key)

        async def set(self, key, value, ttl=None):
            self.set_calls.append(ttl)
            self.store[key] = value

        async def delete(self, key):
            self.store.pop(key, None)

        async def clear(self):
            self.store.clear()

    monkeypatch.setattr(hybrid_module, '_AIREDIS', types.SimpleNamespace(available=True))
    monkeypatch.setattr(hybrid_module, 'RedisCache', DummyRedisCache)

    cache = hybrid_module.HybridCache(l1_maxsize=2)
    await cache.l2_cache.set('k1', 'v1', None)
    assert await cache.get('k1') == 'v1'
    assert cache.l1_cache['k1'] == 'v1'

    await cache.set('k2', 'v2', ttl=5)
    assert cache.l1_cache['k2'] == 'v2'
    assert await cache.l2_cache.get('k2') == 'v2'
    assert cache.l2_cache.set_calls[-1] == 5

    await cache.delete('missing')

    await cache.delete('k2')
    assert await cache.get('k2') is None
    assert 'k2' not in cache.l1_cache

    await cache.set('k3', 'v3')
    await cache.clear()
    assert await cache.get('k3') is None


@pytest.mark.asyncio
async def test_hybrid_cache_cached_skips_errors(monkeypatch):
    monkeypatch.setattr(hybrid_module, '_AIREDIS', types.SimpleNamespace(available=False))
    cache = hybrid_module.HybridCache(l1_maxsize=2)
    calls = {'count': 0}

    @cache.cached(cache_errors=False)
    async def fail(value):
        calls['count'] += 1
        return Result.failure(ValueError('boom'))

    await fail(1)
    await fail(1)
    assert calls['count'] == 2


@pytest.mark.asyncio
async def test_redis_cache_cached_skips_errors(monkeypatch):
    class DummyRedis:
        def __init__(self, *args, **kwargs):
            self.store = {}

        async def get(self, key):
            return self.store.get(key)

        async def set(self, key, value):
            self.store[key] = value

        async def setex(self, key, ttl, value):
            self.store[key] = value

        async def delete(self, key):
            self.store.pop(key, None)

        async def flushdb(self):
            self.store.clear()

    class DummyRedisOptional:
        available = True
        Redis = DummyRedis

        def require(self, _feature):
            return self

    monkeypatch.setattr(redis_module, '_AIREDIS', DummyRedisOptional())

    cache = redis_module.RedisCache()
    calls = {'count': 0}

    @cache.cached(cache_errors=False)
    async def fail(value):
        calls['count'] += 1
        return Result.failure(ValueError('boom'))

    await fail(1)
    await fail(1)
    assert calls['count'] == 2
