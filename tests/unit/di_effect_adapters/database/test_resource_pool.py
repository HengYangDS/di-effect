"""Tests for provider-neutral resource pooling."""

# ============================================================================
# Imports
# ============================================================================

import queue
from typing import NoReturn

import pytest

import di_effect_adapters.database.resource_pool as pool_module
from di_effect_adapters.database.resource_pool import ResourcePool
from di_effect_adapters.database.resource_pool import normalize_keepalive
from di_effect_adapters.database.resource_pool import normalize_pool_size

# ============================================================================
# Tests
# ============================================================================


def test_resource_pool_reuses_instances() -> None:
    created = []

    def factory() -> object:
        resource = object()
        created.append(resource)
        return resource

    pool = ResourcePool(factory, max_size=1)
    first = pool.acquire()
    pool.release(first)
    second = pool.acquire()

    assert second is first
    pool.release(second)
    assert len(created) == 1


def test_resource_pool_refreshes_after_keepalive(monkeypatch: pytest.MonkeyPatch) -> None:
    now = [0.0]
    monkeypatch.setattr(pool_module.time, 'time', lambda: now[0])
    created = []

    def factory() -> object:
        resource = object()
        created.append(resource)
        return resource

    pool = ResourcePool(factory, max_size=1, keepalive_s=1.0)
    first = pool.acquire()
    pool.release(first)
    now[0] = 2.0
    second = pool.acquire()

    assert second is not first
    pool.release(second)
    assert len(created) == 2


def test_resource_pool_close_closes_resources() -> None:
    class Resource:
        def __init__(self) -> None:
            self.closed = False

        def close(self) -> None:
            self.closed = True

    pool = ResourcePool(Resource, max_size=1)
    resource = pool.acquire()
    pool.release(resource)
    pool.close()

    assert resource.closed is True
    with pytest.raises(RuntimeError):
        pool.acquire()


def test_resource_pool_properties_and_validation() -> None:
    pool = ResourcePool(object, max_size=2, keepalive_s=0.5)

    assert pool.max_size == 2
    assert pool.keepalive_s == 0.5

    with pytest.raises(ValueError):
        normalize_pool_size(0, field='max_size')
    with pytest.raises(ValueError):
        normalize_keepalive(-1, field='keepalive_s')


def test_resource_pool_release_none_is_noop() -> None:
    pool = ResourcePool(object, max_size=1)

    pool.release(None)


def test_resource_pool_release_when_closed_closes_resource() -> None:
    closed = []

    def close(resource: object) -> None:
        closed.append(resource)

    pool = ResourcePool(object, max_size=1, close=close)
    resource = pool.acquire()
    pool.close()
    pool.release(resource)

    assert closed == [resource]


def test_resource_pool_release_queue_full_decrements_created() -> None:
    closed = []

    def close(resource: object) -> None:
        closed.append(resource)

    pool = ResourcePool(object, max_size=1, close=close)
    first = pool.acquire()
    pool.release(first)

    extra = object()
    pool.release(extra)

    assert closed == [extra]
    assert pool._created == 0


def test_resource_pool_acquire_times_out() -> None:
    pool = ResourcePool(object, max_size=1)
    resource = pool.acquire()

    with pytest.raises(TimeoutError):
        pool.acquire(timeout=0.01)

    pool.release(resource)


def test_resource_pool_acquire_closed_inside_lock(monkeypatch: pytest.MonkeyPatch) -> None:
    pool = ResourcePool(object, max_size=1)

    def get_nowait() -> NoReturn:
        pool._closed = True
        raise queue.Empty

    monkeypatch.setattr(pool._queue, 'get_nowait', get_nowait)

    with pytest.raises(RuntimeError):
        pool.acquire()


def test_resource_pool_refreshes_on_blocking_get(monkeypatch: pytest.MonkeyPatch) -> None:
    now = [10.0]
    monkeypatch.setattr(pool_module.time, 'time', lambda: now[0])

    closed = []
    created = []

    def factory() -> object:
        resource = object()
        created.append(resource)
        return resource

    def close(resource: object) -> None:
        closed.append(resource)

    pool = ResourcePool(factory, max_size=1, keepalive_s=1.0, close=close)
    pool._created = 1
    stale_resource = object()

    class PoolQueue:
        def get_nowait(self) -> NoReturn:
            raise queue.Empty

        def get(self, timeout: object = None) -> object:
            _ = timeout
            return stale_resource, 0.0

    pool._queue = PoolQueue()
    refreshed = pool.acquire()

    assert refreshed in created
    assert closed == [stale_resource]


def test_resource_pool_blocking_get_returns_resource() -> None:
    pool = ResourcePool(object, max_size=1, keepalive_s=0.0)
    pool._created = 1
    resource = object()

    class PoolQueue:
        def get_nowait(self) -> NoReturn:
            raise queue.Empty

        def get(self, timeout: object = None) -> object:
            _ = timeout
            return resource, pool_module.time.time()

    pool._queue = PoolQueue()

    assert pool.acquire() is resource


def test_resource_pool_resource_scope_releases() -> None:
    created = []

    def factory() -> object:
        resource = object()
        created.append(resource)
        return resource

    pool = ResourcePool(factory, max_size=1)
    with pool.resource_scope() as resource:
        assert resource in created
    reused = pool.acquire()

    assert reused is created[0]
    pool.release(reused)
