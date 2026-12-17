"""Tests for provider-neutral resource pooling."""

# ============================================================================
# Imports
# ============================================================================

import threading
import time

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
    monkeypatch.setattr(pool_module.time, "monotonic", lambda: now[0])
    created = []
    closed = []

    def factory() -> object:
        resource = object()
        created.append(resource)
        return resource

    def close(resource: object) -> None:
        closed.append(resource)

    pool = ResourcePool(factory, max_size=1, keepalive_s=1.0, close=close)
    first = pool.acquire()
    pool.release(first)
    now[0] = 2.0
    second = pool.acquire()

    assert second is not first
    assert closed == [first]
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
        normalize_pool_size(0, field="max_size")
    with pytest.raises(ValueError):
        normalize_keepalive(-1, field="keepalive_s")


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


def test_resource_pool_release_when_idle_full_closes_extra() -> None:
    closed = []

    def close(resource: object) -> None:
        closed.append(resource)

    pool = ResourcePool(object, max_size=1, close=close)
    first = pool.acquire()
    pool.release(first)

    extra = object()
    pool.release(extra)

    assert closed == [extra]
    assert pool.acquire(timeout=0.5) is first
    pool.release(first)


def test_resource_pool_acquire_times_out() -> None:
    pool = ResourcePool(object, max_size=1)
    resource = pool.acquire()

    with pytest.raises(TimeoutError):
        pool.acquire(timeout=0.01)

    pool.release(resource)


def test_resource_pool_blocked_acquire_gets_released_resource() -> None:
    created = []

    def factory() -> object:
        resource = object()
        created.append(resource)
        return resource

    pool = ResourcePool(factory, max_size=1)
    held = pool.acquire()
    results: list[object] = []

    def waiter() -> None:
        results.append(pool.acquire(timeout=2.0))

    thread = threading.Thread(target=waiter, daemon=True)
    thread.start()
    time.sleep(0.05)
    pool.release(held)
    thread.join(timeout=2.0)

    assert not thread.is_alive()
    assert results == [held]
    assert len(created) == 1


def test_resource_pool_factory_failure_releases_capacity() -> None:
    attempts = []

    def factory() -> object:
        attempts.append(1)
        if len(attempts) == 1:
            raise RuntimeError("boom")
        return object()

    pool = ResourcePool(factory, max_size=1)
    with pytest.raises(RuntimeError, match="boom"):
        pool.acquire()

    resource = pool.acquire(timeout=0.5)
    assert resource is not None
    pool.release(resource)


def test_resource_pool_keepalive_refresh_failure_releases_capacity(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = [0.0]
    monkeypatch.setattr(pool_module.time, "monotonic", lambda: now[0])
    calls = []

    def factory() -> object:
        calls.append(1)
        if len(calls) == 2:
            raise RuntimeError("refresh failed")
        return object()

    pool = ResourcePool(factory, max_size=1, keepalive_s=1.0)
    first = pool.acquire()
    pool.release(first)
    now[0] = 2.0

    with pytest.raises(RuntimeError, match="refresh failed"):
        pool.acquire(timeout=0.5)

    refreshed = pool.acquire(timeout=0.5)
    assert refreshed is not first
    assert len(calls) == 3
    pool.release(refreshed)


def test_resource_pool_close_wakes_blocked_acquire() -> None:
    pool = ResourcePool(object, max_size=1)
    held = pool.acquire()
    outcomes: list[BaseException] = []
    started = threading.Event()

    def waiter() -> None:
        started.set()
        try:
            pool.acquire()
        except RuntimeError as exc:
            outcomes.append(exc)

    thread = threading.Thread(target=waiter, daemon=True)
    thread.start()
    assert started.wait(timeout=2.0)
    time.sleep(0.05)
    pool.close()
    thread.join(timeout=2.0)

    assert not thread.is_alive()
    assert len(outcomes) == 1
    assert isinstance(outcomes[0], RuntimeError)
    pool.release(held)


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
