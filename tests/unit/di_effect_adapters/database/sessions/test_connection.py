"""Tests for database-session connection leasing."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.sessions.connection import acquire_connection
from di_effect_adapters.database.sessions.connection import acquire_connection_async
from di_effect_adapters.database.sessions.connection import release_connection
from di_effect_adapters.database.sessions.connection import release_connection_async
from tests.unit.di_effect_adapters.database.sessions.support.stubs import Connection

# ============================================================================
# Tests
# ============================================================================


def test_acquire_connection_uses_callback() -> None:
    pool = object()
    connection = Connection()

    def acquire(value: object) -> object:
        if value is pool:
            return connection
        return None

    result = acquire_connection(pool, acquire)

    assert result is connection


def test_acquire_connection_uses_pool_methods_in_order() -> None:
    class Pool:
        def connect(self) -> object:
            return Connection()

    connection = acquire_connection(Pool(), None)

    assert isinstance(connection, Connection)


def test_acquire_connection_requires_pool_method() -> None:
    with pytest.raises(AttributeError):
        acquire_connection(object(), None)


def test_release_connection_uses_callback() -> None:
    calls = []
    pool = object()
    connection = Connection()

    def release(value: object, current: object) -> None:
        calls.append((value, current))

    release_connection(pool, connection, release)

    assert calls == [(pool, connection)]
    assert connection.closed is False


def test_release_connection_uses_pool_method_then_close_fallback() -> None:
    class Pool:
        def __init__(self) -> None:
            self.released = None

        def putconn(self, connection: object) -> None:
            self.released = connection

    pool = Pool()
    connection = Connection()
    release_connection(pool, connection, None)

    assert pool.released is connection
    assert connection.closed is False


def test_release_connection_falls_back_to_close() -> None:
    connection = Connection()
    release_connection(object(), connection, None)

    assert connection.closed is True


@pytest.mark.asyncio
async def test_acquire_connection_async_uses_callback() -> None:
    pool = object()
    connection = Connection()

    async def acquire(value: object) -> object:
        return connection if value is pool else None

    result = await acquire_connection_async(pool, acquire)

    assert result is connection


@pytest.mark.asyncio
async def test_acquire_connection_async_requires_pool_method() -> None:
    with pytest.raises(AttributeError):
        await acquire_connection_async(object(), None)


@pytest.mark.asyncio
async def test_release_connection_async_uses_callback() -> None:
    calls = []
    pool = object()
    connection = Connection()

    async def release(value: object, current: object) -> None:
        calls.append((value, current))

    await release_connection_async(pool, connection, release)

    assert calls == [(pool, connection)]
    assert connection.closed is False


@pytest.mark.asyncio
async def test_release_connection_async_falls_back_to_close() -> None:
    connection = Connection()
    await release_connection_async(object(), connection, None)

    assert connection.closed is True
