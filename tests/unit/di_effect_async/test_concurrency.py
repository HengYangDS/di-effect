"""Tests for di-effect-async helpers."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

import pytest

from di_effect_async.concurrency import gather_with_limit
from di_effect_async.concurrency import map_async
from di_effect_async.scopes import request_scope
from di_effect_async.scopes import session_scope
from di_effect_async.scopes import tenant_scope
from di_effect_core.keys.core import NameKey
from di_effect_core.scope.manager import ScopeManager

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.asyncio
async def test_gather_with_limit_respects_limit():
    active = 0
    max_active = 0
    lock = asyncio.Lock()

    async def worker():
        nonlocal active, max_active
        async with lock:
            active += 1
            max_active = max(max_active, active)
        await asyncio.sleep(0.01)
        async with lock:
            active -= 1
        return 1

    results = await gather_with_limit([worker() for _ in range(5)], limit=2)
    assert results == [1, 1, 1, 1, 1]
    assert max_active <= 2


@pytest.mark.asyncio
async def test_map_async_preserves_order():
    async def fn(value: int) -> int:
        await asyncio.sleep(0.001)
        return value * 2

    results = await map_async(fn, [1, 2, 3], limit=2)
    assert results == [2, 4, 6]


@pytest.mark.asyncio
async def test_gather_with_limit_empty_returns_empty():
    results = await gather_with_limit([], limit=2)
    assert results == []


@pytest.mark.asyncio
async def test_gather_with_limit_rejects_invalid_limit():
    with pytest.raises(ValueError):
        await gather_with_limit([], limit=0)


@pytest.mark.asyncio
async def test_gather_with_limit_accepts_future():
    loop = asyncio.get_running_loop()
    future = loop.create_future()
    future.set_result(42)
    results = await gather_with_limit([future], limit=1)
    assert results == [42]


@pytest.mark.asyncio
async def test_gather_with_limit_waits_for_all_on_error():
    started = []
    finished = []

    async def worker(name: str, *, fail: bool = False) -> str:
        started.append(name)
        await asyncio.sleep(0)
        finished.append(name)
        if fail:
            raise RuntimeError('boom')
        return name

    coros = [worker('a'), worker('b', fail=True), worker('c')]
    with pytest.raises(RuntimeError):
        await gather_with_limit(coros, limit=2)
    assert set(started) == {'a', 'b', 'c'}
    assert set(finished) == {'a', 'b', 'c'}


@pytest.mark.asyncio
async def test_request_scope_sets_context():
    assert ScopeManager.current() is None
    async with request_scope(user='demo') as scope_context:
        assert ScopeManager.current() is scope_context
        assert scope_context.get(NameKey('user')) == 'demo'
    assert ScopeManager.current() is None


@pytest.mark.asyncio
async def test_session_scope_sets_context():
    assert ScopeManager.current_session() is None
    async with session_scope(tenant='acme') as scope_context:
        assert ScopeManager.current_session() is scope_context
        assert scope_context.get(NameKey('tenant')) == 'acme'
    assert ScopeManager.current_session() is None


@pytest.mark.asyncio
async def test_tenant_scope_sets_session_context():
    assert ScopeManager.current_session() is None
    async with tenant_scope(tenant='acme') as scope_context:
        assert ScopeManager.current_session() is scope_context
        assert scope_context.get(NameKey('tenant')) == 'acme'
    assert ScopeManager.current_session() is None
