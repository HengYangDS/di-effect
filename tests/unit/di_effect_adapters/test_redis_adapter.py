"""Tests for Redis cache adapter modules."""

# ============================================================================
# Imports
# ============================================================================

import importlib.util
import sys
from typing import NoReturn

import pytest

import di_effect_adapters.cache.redis as redis_module
from di_effect_adapters.cache.hybrid_policy import HybridCacheMetrics
from di_effect_adapters.cache.hybrid_policy import HybridCachePolicy
from di_effect_adapters.cache.hybrid_policy import should_enable_hybrid_cache
from di_effect_adapters.cache.redis import create_redis_client
from di_effect_adapters.cache.redis import read_redis_snapshot
from di_effect_adapters.cache.redis_settings import resolve_redis_settings
from di_effect_core.exceptions.resolution.optional import DependencyError
from di_effect_core.optional.core import optional_available
from di_effect_core.result.base import Result
from di_effect_core.runtime.cache import CacheInvalidator
from di_effect_core.runtime.cache import cached
from tests._namespace import TestNamespace
from tests._namespace import module_double

# ============================================================================
# Fakes
# ============================================================================


class FakeRedis:
    def __init__(self) -> None:
        self._data = {
            b'key:1': (b'string', b'value-1'),
            b'key:2': (b'hash', {b'a': b'1'}),
        }

    def scan(self, cursor: object = 0, match: object = None, count: object = 1000) -> object:
        return 0, list(self._data.keys())

    def type(self, key: object) -> object:
        return self._data[key][0]

    def get(self, key: object) -> object:
        return self._data[key][1]

    def hgetall(self, key: object) -> object:
        return self._data[key][1]

    def lrange(self, key: object, start: object, end: object) -> object:
        return []

    def smembers(self, key: object) -> object:
        return set()

    def zrange(self, key: object, start: object, end: object, withscores: object = True) -> object:
        return []


class FakeRedisComplex:
    def __init__(self) -> None:
        self._data = {
            b'key:1': (b'string', b'value-1'),
            b'key:2': (b'list', [b'a', b'b']),
            b'key:3': (b'set', {b'a', b'b'}),
        }

    def scan(self, cursor: object = 0, match: object = None, count: object = 1000) -> object:
        return 0, list(self._data.keys())

    def type(self, key: object) -> object:
        return self._data[key][0]

    def get(self, key: object) -> object:
        return self._data[key][1]

    def lrange(self, key: object, start: object, end: object) -> object:
        return self._data[key][1]

    def smembers(self, key: object) -> object:
        return self._data[key][1]

    def hgetall(self, key: object) -> object:
        return {}

    def zrange(self, key: object, start: object, end: object, withscores: object = True) -> object:
        return []


class FakeRedisLoop:
    def __init__(self) -> None:
        self._data = {
            b'key:1': (b'string', b'value-1'),
        }
        self.calls = 0

    def scan(self, cursor: object = 0, match: object = None, count: object = 1000) -> object:
        self.calls += 1
        if self.calls == 1:
            return 1, list(self._data.keys())
        return 0, []

    def type(self, key: object) -> object:
        return self._data[key][0]

    def get(self, key: object) -> object:
        return self._data[key][1]

    def hgetall(self, key: object) -> object:
        return {}

    def lrange(self, key: object, start: object, end: object) -> object:
        return []

    def smembers(self, key: object) -> object:
        return set()

    def zrange(self, key: object, start: object, end: object, withscores: object = True) -> object:
        return []


class FakeRedisBadCursor(FakeRedisLoop):
    def scan(self, cursor: object = 0, match: object = None, count: object = 1000) -> object:
        return 'bad', list(self._data.keys())


class FakeRedisMixed:
    def __init__(self) -> None:
        self._data = {
            b'key:set': (b'set', {b'a', b'b'}),
            b'key:zset': (b'zset', [(b'a', 1.0), (b'b', 2.0)]),
            b'key:int': (b'string', 123),
        }

    def scan(self, cursor: object = 0, match: object = None, count: object = 1000) -> object:
        return 0, list(self._data.keys())

    def type(self, key: object) -> object:
        return self._data[key][0]

    def get(self, key: object) -> object:
        return self._data[key][1]

    def hgetall(self, key: object) -> object:
        return {}

    def lrange(self, key: object, start: object, end: object) -> object:
        return []

    def smembers(self, key: object) -> object:
        return self._data[key][1]

    def zrange(self, key: object, start: object, end: object, withscores: object = True) -> object:
        return self._data[key][1]


class FakeDriver:
    def __init__(self) -> None:
        self.calls = []

    def from_url(self, url: object, **kwargs: object) -> object:
        self.calls.append(('from_url', url, kwargs))
        return ('client', url, kwargs)

    class Redis:
        def __init__(self, **kwargs: object) -> None:
            self.kwargs = kwargs


# ============================================================================
# Tests
# ============================================================================


def test_resolve_redis_settings_defaults_to_localhost(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv('DI_EFFECT_REDIS_HOST', raising=False)
    monkeypatch.delenv('DI_EFFECT_REDIS_PORT', raising=False)
    monkeypatch.delenv('DI_EFFECT_REDIS_DB', raising=False)
    monkeypatch.delenv('DI_EFFECT_DEFAULT_HOST', raising=False)

    settings = resolve_redis_settings()

    assert settings.host == 'localhost'
    assert settings.port == 6379
    assert settings.db == 0


def test_resolve_redis_settings_prefers_env_override(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv('DI_EFFECT_REDIS_HOST', 'cache.internal')
    monkeypatch.setenv('DI_EFFECT_REDIS_PORT', '6380')
    monkeypatch.setenv('DI_EFFECT_REDIS_DB', '2')
    monkeypatch.setenv('DI_EFFECT_DEFAULT_HOST', 'localhost')

    settings = resolve_redis_settings()

    assert settings.host == 'cache.internal'
    assert settings.port == 6380
    assert settings.db == 2


def test_read_redis_snapshot_decodes_values() -> None:
    snapshot = read_redis_snapshot(client=FakeRedis())
    assert snapshot['key:1']['type'] == 'string'
    assert snapshot['key:1']['value'] == 'value-1'
    assert snapshot['key:2']['type'] == 'hash'
    assert snapshot['key:2']['value']['a'] == '1'


def test_read_redis_snapshot_invalid_count() -> None:
    with pytest.raises(ValueError):
        read_redis_snapshot(client=FakeRedis(), count=0)


def test_read_redis_snapshot_include_types_and_decode_disabled() -> None:
    snapshot = read_redis_snapshot(client=FakeRedisComplex(), include_types=('list',), decode=True)
    assert list(snapshot.keys()) == ['key:2']
    assert snapshot['key:2']['type'] == 'list'

    raw_snapshot = read_redis_snapshot(client=FakeRedisComplex(), decode=False)
    assert "b'key:1'" in raw_snapshot


def test_read_redis_snapshot_scan_invalid() -> None:
    class _BadRedis(FakeRedis):
        def scan(self, cursor: object = 0, match: object = None, count: object = 1000) -> str:
            return 'bad'

    with pytest.raises(ValueError):
        read_redis_snapshot(client=_BadRedis())


def test_read_redis_snapshot_cursor_loop() -> None:
    client = FakeRedisLoop()
    snapshot = read_redis_snapshot(client=client)
    assert snapshot['key:1']['value'] == 'value-1'
    assert client.calls == 2


def test_read_redis_snapshot_bad_cursor_coerced() -> None:
    snapshot = read_redis_snapshot(client=FakeRedisBadCursor())
    assert snapshot['key:1']['value'] == 'value-1'


def test_read_redis_snapshot_include_set_and_zset() -> None:
    snapshot = read_redis_snapshot(client=FakeRedisMixed(), include_types=('set', 'zset'))
    assert 'key:set' in snapshot
    assert 'key:zset' in snapshot
    assert snapshot['key:set']['type'] == 'set'
    assert snapshot['key:zset']['type'] == 'zset'


def test_read_redis_snapshot_decodes_non_string_value() -> None:
    snapshot = read_redis_snapshot(client=FakeRedisMixed(), include_types=('string',))
    assert snapshot['key:int']['value'] == 123


def test_create_redis_client_url_and_args() -> None:
    driver = FakeDriver()
    client = create_redis_client(url='redis://localhost:6379/0', module=driver, socket_timeout=1)
    assert client[0] == 'client'
    assert driver.calls


def test_create_redis_client_prefers_url() -> None:
    calls = []

    class Driver:
        @staticmethod
        def from_url(url: object, **kwargs: object) -> str:
            calls.append((url, kwargs))
            return 'redis-url'

    client = create_redis_client(url='redis://localhost/0', module=Driver, socket_timeout=1)
    assert client == 'redis-url'
    assert calls == [('redis://localhost/0', {'socket_timeout': 1})]


def test_create_redis_client_falls_back_when_from_url_missing() -> None:
    calls = []

    class Driver:
        class Redis:
            def __init__(self, **kwargs: object) -> None:
                calls.append(kwargs)

    client = create_redis_client(url='redis://localhost/0', module=Driver)
    assert isinstance(client, Driver.Redis)
    assert calls == [{'host': 'localhost', 'port': 6379, 'db': 0}]


def test_create_redis_client_uses_class() -> None:
    calls = []

    class Driver:
        class Redis:
            def __init__(self, **kwargs: object) -> None:
                calls.append(kwargs)

    client = create_redis_client(host='localhost', port=6379, db=1, module=Driver)
    assert isinstance(client, Driver.Redis)
    assert calls == [{'host': 'localhost', 'port': 6379, 'db': 1}]


def test_create_redis_client_invalid_args_and_missing_class() -> None:
    with pytest.raises(ValueError):
        create_redis_client(host='localhost', port=0, module=FakeDriver())
    with pytest.raises(ValueError):
        create_redis_client(host='localhost', port=6379, db=-1, module=FakeDriver())

    class _NoRedis:
        pass

    with pytest.raises(AttributeError):
        create_redis_client(host='localhost', module=_NoRedis())


def test_read_redis_snapshot_creates_client_from_url() -> None:
    class _Driver:
        def __init__(self) -> None:
            self.calls = []

        def from_url(self, url: object, **kwargs: object) -> object:
            self.calls.append(('from_url', url, kwargs))
            return FakeRedis()

    driver = _Driver()
    snapshot = read_redis_snapshot(url='redis://localhost:6379/0', module=driver)
    assert snapshot['key:1']['value'] == 'value-1'
    assert driver.calls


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
        def require(_feature: object = '') -> NoReturn:
            raise DependencyError("Package 'redis' not installed")

    monkeypatch.setattr(redis_module, '_AIREDIS', MissingRedis())
    with pytest.raises(DependencyError):
        redis_module.RedisCache()


def test_redis_module_import_success() -> None:
    fake_redis = module_double('redis')
    fake_asyncio = module_double('redis.asyncio')

    class DummyRedis:
        def __init__(self, *args: object, **kwargs: object) -> None:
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


def test_redis_cache_cached_rejects_sync(monkeypatch: pytest.MonkeyPatch) -> None:
    class DummyRedis:
        def __init__(self, *args: object, **kwargs: object) -> None:
            pass

    class DummyRedisOptional:
        available = True
        Redis = DummyRedis

        def require(self, _feature: object) -> object:
            return self

    monkeypatch.setattr(redis_module, '_AIREDIS', DummyRedisOptional())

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

        async def delete(self, key: object) -> None:
            self.store.pop(key, None)

        async def flushdb(self) -> None:
            self.store.clear()

    class DummyRedisOptional:
        available = True
        Redis = DummyRedis

        def require(self, _feature: object) -> object:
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
    async def compute(value: object) -> object:
        calls['count'] += 1
        return value + 1

    assert await compute(1) == 2
    assert await compute(1) == 2
    assert calls['count'] == 1


@pytest.mark.asyncio
async def test_hybrid_cache_l1_only(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(redis_module, '_AIREDIS', TestNamespace(available=False))
    cache = redis_module.HybridCache(l1_maxsize=2)

    await cache.set('a', 1)
    assert await cache.get('a') == 1
    await cache.delete('a')
    assert await cache.get('a') is None

    await cache.set('b', 2)
    await cache.clear()
    assert await cache.get('b') is None

    calls = {'count': 0}

    @cache.cached()
    async def compute(value: object) -> object:
        calls['count'] += 1
        return value + 1

    assert await compute(2) == 3
    assert await compute(2) == 3
    assert calls['count'] == 1


def test_hybrid_cache_cached_rejects_sync(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(redis_module, '_AIREDIS', TestNamespace(available=False))
    cache = redis_module.HybridCache(l1_maxsize=2)

    @cache.cached()
    def compute(value: object) -> object:
        return value

    with pytest.raises(TypeError):
        compute(1)


def test_cache_invalidator_branch_paths() -> None:
    invalidator = CacheInvalidator()

    @invalidator.register('users')
    @cached(maxsize=10, strategy='lru')
    def cached_user(value: object) -> object:
        return value

    @invalidator.register('users')
    def plain_user(value: object) -> object:
        return value

    assert len(invalidator.caches['users']) == 1

    invalidator.invalidate('missing')
    invalidator.caches['users'].append(plain_user)
    invalidator.invalidate('users')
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

        async def delete(self, key: object) -> None:
            self.store.pop(key, None)

        async def clear(self) -> None:
            self.store.clear()

    monkeypatch.setattr(redis_module, '_AIREDIS', TestNamespace(available=True))
    monkeypatch.setattr(redis_module, 'RedisCache', DummyRedisCache)

    cache = redis_module.HybridCache(l1_maxsize=2)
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
async def test_hybrid_cache_cached_skips_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(redis_module, '_AIREDIS', TestNamespace(available=False))
    cache = redis_module.HybridCache(l1_maxsize=2)
    calls = {'count': 0}

    @cache.cached(cache_errors=False)
    async def fail(value: object) -> object:
        calls['count'] += 1
        return Result.failure(ValueError('boom'))

    await fail(1)
    await fail(1)
    assert calls['count'] == 2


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

        async def delete(self, key: object) -> None:
            self.store.pop(key, None)

        async def flushdb(self) -> None:
            self.store.clear()

    class DummyRedisOptional:
        available = True
        Redis = DummyRedis

        def require(self, _feature: object) -> object:
            return self

    monkeypatch.setattr(redis_module, '_AIREDIS', DummyRedisOptional())

    cache = redis_module.RedisCache()
    calls = {'count': 0}

    @cache.cached(cache_errors=False)
    async def fail(value: object) -> object:
        calls['count'] += 1
        return Result.failure(ValueError('boom'))

    await fail(1)
    await fail(1)
    assert calls['count'] == 2
