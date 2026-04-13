"""Tests for di_effect_adapters.pool."""

# ============================================================================
# Imports
# ============================================================================

import queue

import pytest

import di_effect_adapters.pool as pool_module
from di_effect_adapters.pool import ResourcePool
from di_effect_adapters.pool import normalize_keepalive
from di_effect_adapters.pool import normalize_pool_size

# ============================================================================
# Tests
# ============================================================================


def test_resource_pool_reuses_instances():
    created = []

    def factory():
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


def test_resource_pool_refreshes_after_keepalive(monkeypatch):
    now = [0.0]
    monkeypatch.setattr(pool_module, '_now', lambda: now[0])
    created = []

    def factory():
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


def test_resource_pool_close_closes_resources():
    class Resource:
        def __init__(self):
            self.closed = False

        def close(self):
            self.closed = True

    pool = ResourcePool(Resource, max_size=1)
    resource = pool.acquire()
    pool.release(resource)
    pool.close()
    assert resource.closed is True
    with pytest.raises(RuntimeError):
        pool.acquire()


def test_resource_pool_properties_and_validation():
    pool = ResourcePool(object, max_size=2, keepalive_s=0.5)
    assert pool.max_size == 2
    assert pool.keepalive_s == 0.5

    with pytest.raises(ValueError):
        normalize_pool_size(0, field='max_size')
    with pytest.raises(ValueError):
        normalize_keepalive(-1, field='keepalive_s')


def test_resource_pool_release_none_is_noop():
    pool = ResourcePool(object, max_size=1)
    pool.release(None)


def test_resource_pool_release_when_closed_closes_resource():
    closed = []

    def close(resource):
        closed.append(resource)

    pool = ResourcePool(object, max_size=1, close=close)
    resource = pool.acquire()
    pool.close()
    pool.release(resource)
    assert closed == [resource]


def test_resource_pool_release_queue_full_decrements_created():
    closed = []

    def close(resource):
        closed.append(resource)

    pool = ResourcePool(object, max_size=1, close=close)
    first = pool.acquire()
    pool.release(first)

    extra = object()
    pool.release(extra)
    assert closed == [extra]
    assert pool._created == 0


def test_resource_pool_acquire_times_out():
    pool = ResourcePool(object, max_size=1)
    resource = pool.acquire()
    with pytest.raises(TimeoutError):
        pool.acquire(timeout=0.01)
    pool.release(resource)


def test_resource_pool_acquire_closed_inside_lock(monkeypatch):
    pool = ResourcePool(object, max_size=1)

    def _get_nowait():
        pool._closed = True
        raise queue.Empty

    monkeypatch.setattr(pool._queue, 'get_nowait', _get_nowait)
    with pytest.raises(RuntimeError):
        pool.acquire()


def test_resource_pool_refreshes_on_blocking_get(monkeypatch):
    now = [10.0]
    monkeypatch.setattr(pool_module, '_now', lambda: now[0])

    closed = []
    created = []

    def factory():
        resource = object()
        created.append(resource)
        return resource

    def close(resource):
        closed.append(resource)

    pool = ResourcePool(factory, max_size=1, keepalive_s=1.0, close=close)
    pool._created = 1

    stale_resource = object()

    class _Queue:
        def get_nowait(self):
            raise queue.Empty

        def get(self, timeout=None):
            _ = timeout
            return stale_resource, 0.0

    pool._queue = _Queue()
    refreshed = pool.acquire()
    assert refreshed in created
    assert closed == [stale_resource]


def test_resource_pool_blocking_get_returns_resource():
    pool = ResourcePool(object, max_size=1, keepalive_s=0.0)
    pool._created = 1
    resource = object()

    class _Queue:
        def get_nowait(self):
            raise queue.Empty

        def get(self, timeout=None):
            _ = timeout
            return resource, pool_module._now()

    pool._queue = _Queue()
    assert pool.acquire() is resource


def test_resource_pool_resource_scope_releases():
    created = []

    def factory():
        resource = object()
        created.append(resource)
        return resource

    pool = ResourcePool(factory, max_size=1)
    with pool.resource_scope() as resource:
        assert resource in created
    reused = pool.acquire()
    assert reused is created[0]
    pool.release(reused)
