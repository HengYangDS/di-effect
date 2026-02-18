"""Tests for di_effect_db.sessions."""

# ============================================================================
# Imports
# ============================================================================

import queue

import pytest

from di_effect_core.keys.core import NameKey
from di_effect_core.scope.manager import ScopeManager
from di_effect_db.sessions import pool as pool_module
from di_effect_db.sessions.async_scope import async_connection_scope
from di_effect_db.sessions.async_scope import async_session_scope
from di_effect_db.sessions.async_scope import async_transaction_scope
from di_effect_db.sessions.pool import ResourcePool
from di_effect_db.sessions.scope import connection_scope
from di_effect_db.sessions.scope import get_connection
from di_effect_db.sessions.scope import get_session
from di_effect_db.sessions.scope import session_scope
from di_effect_db.sessions.scope import transaction_scope

# ============================================================================
# Helpers
# ============================================================================


class Session:
    def __init__(self):
        self.closed = False
        self.committed = False
        self.rolled_back = False

    def close(self):
        self.closed = True

    def commit(self):
        self.committed = True

    def rollback(self):
        self.rolled_back = True


class AsyncSession:
    def __init__(self):
        self.closed = False
        self.committed = False
        self.rolled_back = False

    def close(self):
        self.closed = True

    async def commit(self):
        self.committed = True

    async def rollback(self):
        self.rolled_back = True


class NoCloseSession:
    pass


class SessionNoCommit:
    def __init__(self):
        self.closed = False
        self.rolled_back = False

    def close(self):
        self.closed = True

    def rollback(self):
        self.rolled_back = True


class SessionNoRollback:
    def __init__(self):
        self.closed = False
        self.committed = False

    def close(self):
        self.closed = True

    def commit(self):
        self.committed = True


class AsyncSessionNoCommit:
    def __init__(self):
        self.closed = False
        self.rolled_back = False

    def close(self):
        self.closed = True

    async def rollback(self):
        self.rolled_back = True


class AsyncSessionNoRollback:
    def __init__(self):
        self.closed = False
        self.committed = False

    def close(self):
        self.closed = True

    async def commit(self):
        self.committed = True


class Connection:
    def __init__(self):
        self.closed = False

    def close(self):
        self.closed = True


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
    pool = ResourcePool(lambda: object(), max_size=2, keepalive_s=0.5)
    assert pool.max_size == 2
    assert pool.keepalive_s == 0.5

    with pytest.raises(ValueError):
        pool_module._normalize_pool_size(0, field='max_size')
    with pytest.raises(ValueError):
        pool_module._normalize_keepalive(-1, field='keepalive_s')


def test_resource_pool_release_none_is_noop():
    pool = ResourcePool(lambda: object(), max_size=1)
    pool.release(None)


def test_resource_pool_release_when_closed_closes_resource():
    closed = []

    def close(resource):
        closed.append(resource)

    pool = ResourcePool(lambda: object(), max_size=1, close=close)
    resource = pool.acquire()
    pool.close()
    pool.release(resource)
    assert closed == [resource]


def test_resource_pool_release_queue_full_decrements_created():
    closed = []

    def close(resource):
        closed.append(resource)

    pool = ResourcePool(lambda: object(), max_size=1, close=close)
    first = pool.acquire()
    pool.release(first)

    extra = object()
    pool.release(extra)
    assert closed == [extra]
    assert pool._created == 0


def test_resource_pool_acquire_times_out():
    pool = ResourcePool(lambda: object(), max_size=1)
    resource = pool.acquire()
    with pytest.raises(TimeoutError):
        pool.acquire(timeout=0.01)
    pool.release(resource)


def test_resource_pool_acquire_closed_inside_lock(monkeypatch):
    pool = ResourcePool(lambda: object(), max_size=1)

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
    pool = ResourcePool(lambda: object(), max_size=1, keepalive_s=0.0)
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


def test_session_scope_binds_and_closes():
    def factory():
        return Session()

    with session_scope(factory) as session:
        assert get_session() is session
        ScopeManager.set_request_instance(NameKey('extra'), 'value')
        assert ScopeManager.get_request_instance(NameKey('extra')) == 'value'

    assert session.closed is True
    assert get_session() is None


def test_session_scope_custom_close():
    calls = []

    def factory():
        return Session()

    def close(session):
        calls.append(session)

    with session_scope(factory, close=close) as session:
        assert get_session() is session

    assert calls == [session]


@pytest.mark.asyncio
async def test_async_session_scope_binds_and_closes():
    async def factory():
        return AsyncSession()

    async with async_session_scope(factory) as session:
        assert get_session() is session

    assert session.closed is True


@pytest.mark.asyncio
async def test_async_session_scope_custom_close():
    calls = []

    async def factory():
        return AsyncSession()

    async def close(session):
        calls.append(session)

    async with async_session_scope(factory, close=close) as session:
        assert get_session() is session

    assert calls == [session]


def test_session_scope_without_close_method():
    def factory():
        return NoCloseSession()

    with session_scope(factory) as session:
        assert get_session() is session

    assert get_session() is None


@pytest.mark.asyncio
async def test_async_session_scope_with_sync_factory():
    def factory():
        return NoCloseSession()

    async with async_session_scope(factory) as session:
        assert get_session() is session


def test_transaction_scope_commit_and_close():
    def factory():
        return Session()

    with transaction_scope(factory) as session:
        assert get_session() is session

    assert session.committed is True
    assert session.rolled_back is False
    assert session.closed is True


def test_transaction_scope_rollback_on_error():
    def factory():
        return Session()

    with pytest.raises(RuntimeError), transaction_scope(factory) as session:
        assert get_session() is session
        raise RuntimeError('boom')

    assert session.committed is False
    assert session.rolled_back is True
    assert session.closed is True


@pytest.mark.asyncio
async def test_async_transaction_scope_commit_and_close():
    async def factory():
        return AsyncSession()

    async with async_transaction_scope(factory) as session:
        assert get_session() is session

    assert session.committed is True
    assert session.rolled_back is False
    assert session.closed is True


@pytest.mark.asyncio
async def test_async_transaction_scope_rollback_on_error():
    async def factory():
        return AsyncSession()

    with pytest.raises(RuntimeError):
        async with async_transaction_scope(factory) as session:
            assert get_session() is session
            raise RuntimeError('boom')

    assert session.committed is False
    assert session.rolled_back is True
    assert session.closed is True


def test_transaction_scope_custom_commit_rollback():
    calls = []

    def factory():
        return Session()

    def commit(session):
        calls.append(('commit', session))

    def rollback(session):
        calls.append(('rollback', session))

    with transaction_scope(factory, commit=commit, rollback=rollback) as session:
        assert get_session() is session

    assert calls == [('commit', session)]


def test_transaction_scope_rollback_callback():
    calls = []

    def factory():
        return Session()

    def rollback(session):
        calls.append(('rollback', session))

    with pytest.raises(RuntimeError), transaction_scope(factory, rollback=rollback) as session:
        assert get_session() is session
        raise RuntimeError('boom')

    assert calls == [('rollback', session)]


def test_transaction_scope_without_commit_method():
    def factory():
        return SessionNoCommit()

    with transaction_scope(factory) as session:
        assert get_session() is session

    assert session.rolled_back is False
    assert session.closed is True


def test_transaction_scope_without_rollback_method():
    def factory():
        return SessionNoRollback()

    with pytest.raises(RuntimeError), transaction_scope(factory) as session:
        assert get_session() is session
        raise RuntimeError('boom')

    assert session.committed is False
    assert session.closed is True


@pytest.mark.asyncio
async def test_async_transaction_scope_custom_commit_rollback():
    calls = []

    async def factory():
        return AsyncSession()

    async def commit(session):
        calls.append(('commit', session))

    async def rollback(session):
        calls.append(('rollback', session))

    async with async_transaction_scope(factory, commit=commit, rollback=rollback) as session:
        assert get_session() is session

    assert calls == [('commit', session)]


@pytest.mark.asyncio
async def test_async_transaction_scope_rollback_callback():
    calls = []

    async def factory():
        return AsyncSession()

    async def rollback(session):
        calls.append(('rollback', session))

    with pytest.raises(RuntimeError):
        async with async_transaction_scope(factory, rollback=rollback) as session:
            assert get_session() is session
            raise RuntimeError('boom')

    assert calls == [('rollback', session)]


@pytest.mark.asyncio
async def test_async_transaction_scope_without_commit_method():
    async def factory():
        return AsyncSessionNoCommit()

    async with async_transaction_scope(factory) as session:
        assert get_session() is session

    assert session.rolled_back is False
    assert session.closed is True


@pytest.mark.asyncio
async def test_async_transaction_scope_without_rollback_method():
    async def factory():
        return AsyncSessionNoRollback()

    with pytest.raises(RuntimeError):
        async with async_transaction_scope(factory) as session:
            assert get_session() is session
            raise RuntimeError('boom')

    assert session.committed is False
    assert session.closed is True


def test_connection_scope_custom_acquire_release():
    calls = []
    pool = object()
    connection = Connection()

    def acquire(value):
        calls.append(('acquire', value))
        return connection

    def release(value, conn):
        calls.append(('release', value, conn))

    with connection_scope(pool, acquire=acquire, release=release) as current:
        assert current is connection
        assert get_connection() is connection

    assert get_connection() is None
    assert calls == [('acquire', pool), ('release', pool, connection)]


def test_connection_scope_pool_acquire_release():
    class Pool:
        def __init__(self):
            self.acquired = False
            self.released = False
            self.released_conn = None

        def acquire(self):
            self.acquired = True
            return Connection()

        def release(self, connection):
            self.released = True
            self.released_conn = connection

    pool = Pool()
    with connection_scope(pool) as connection:
        assert get_connection() is connection

    assert pool.acquired is True
    assert pool.released is True
    assert pool.released_conn is connection


def test_connection_scope_pool_connect_putconn():
    class Pool:
        acquire = None
        release = None

        def __init__(self):
            self.conn = None
            self.released_conn = None

        def connect(self):
            self.conn = Connection()
            return self.conn

        def putconn(self, connection):
            self.released_conn = connection

    pool = Pool()
    with connection_scope(pool) as connection:
        assert get_connection() is connection

    assert pool.conn is connection
    assert pool.released_conn is connection


def test_connection_scope_fallback_to_close():
    class Pool:
        def connect(self):
            return Connection()

    pool = Pool()
    with connection_scope(pool) as connection:
        assert get_connection() is connection

    assert connection.closed is True


def test_connection_scope_no_release_no_close():
    class Pool:
        def connect(self):
            return object()

    pool = Pool()
    with connection_scope(pool) as connection:
        assert get_connection() is connection


def test_connection_scope_missing_pool_methods():
    class Pool:
        pass

    with pytest.raises(AttributeError), connection_scope(Pool()):
        pass


@pytest.mark.asyncio
async def test_async_connection_scope_custom_acquire_release():
    calls = []
    pool = object()
    connection = Connection()

    async def acquire(value):
        calls.append(('acquire', value))
        return connection

    async def release(value, conn):
        calls.append(('release', value, conn))

    async with async_connection_scope(pool, acquire=acquire, release=release) as current:
        assert current is connection
        assert get_connection() is connection

    assert calls == [('acquire', pool), ('release', pool, connection)]


@pytest.mark.asyncio
async def test_async_connection_scope_pool_connect_putconn():
    class Pool:
        acquire = None
        release = None

        def __init__(self):
            self.conn = None
            self.released_conn = None

        def connect(self):
            self.conn = Connection()
            return self.conn

        def putconn(self, connection):
            self.released_conn = connection

    pool = Pool()
    async with async_connection_scope(pool) as connection:
        assert get_connection() is connection

    assert pool.conn is connection
    assert pool.released_conn is connection


@pytest.mark.asyncio
async def test_async_connection_scope_fallback_to_close():
    class AsyncConnection:
        def __init__(self):
            self.closed = False

        def close(self):
            self.closed = True

    class Pool:
        def connect(self):
            return AsyncConnection()

    pool = Pool()
    async with async_connection_scope(pool) as connection:
        assert get_connection() is connection

    assert connection.closed is True


@pytest.mark.asyncio
async def test_async_connection_scope_no_release_no_close():
    class Pool:
        def connect(self):
            return object()

    pool = Pool()
    async with async_connection_scope(pool) as connection:
        assert get_connection() is connection


@pytest.mark.asyncio
async def test_async_connection_scope_missing_pool_methods():
    class Pool:
        pass

    with pytest.raises(AttributeError):
        async with async_connection_scope(Pool()):
            pass
