"""Tests for async database-session scopes."""

# ============================================================================
# Imports
# ============================================================================

import asyncio

import pytest

from di_effect_adapters.database.sessions.request.async_bindings import async_connection_scope
from di_effect_adapters.database.sessions.request.async_bindings import async_session_scope
from di_effect_adapters.database.sessions.request.async_bindings import async_transaction_scope
from di_effect_adapters.database.sessions.request.lookup import get_connection
from di_effect_adapters.database.sessions.request.lookup import get_session
from di_effect_core.exceptions.configuration.violation import ContractError
from tests._database_session_doubles import AsyncSession
from tests._database_session_doubles import AsyncSessionNoCommit
from tests._database_session_doubles import AsyncSessionNoRollback
from tests._database_session_doubles import Connection
from tests._database_session_doubles import NoCloseSession

# ============================================================================
# Tests
# ============================================================================


@pytest.mark.asyncio
async def test_async_session_scope_binds_and_closes() -> None:
    async with async_session_scope(AsyncSession) as session:
        assert get_session() is session

    assert session.closed is True


@pytest.mark.asyncio
async def test_async_session_scope_custom_close() -> None:
    calls = []

    async def close(session: object) -> None:
        calls.append(session)

    async with async_session_scope(AsyncSession, close=close) as session:
        assert get_session() is session

    assert calls == [session]


@pytest.mark.asyncio
async def test_async_session_scope_with_sync_factory() -> None:
    async with async_session_scope(NoCloseSession) as session:
        assert get_session() is session


@pytest.mark.asyncio
async def test_async_transaction_scope_commit_and_close() -> None:
    async with async_transaction_scope(AsyncSession) as session:
        assert get_session() is session

    assert session.committed is True
    assert session.rolled_back is False
    assert session.closed is True


@pytest.mark.asyncio
async def test_async_transaction_scope_rollback_on_error() -> None:
    with pytest.raises(RuntimeError):
        async with async_transaction_scope(AsyncSession) as session:
            assert get_session() is session
            raise RuntimeError("boom")

    assert session.committed is False
    assert session.rolled_back is True
    assert session.closed is True


@pytest.mark.asyncio
async def test_async_transaction_scope_custom_commit_rollback() -> None:
    calls = []

    async def commit(session: object) -> None:
        calls.append(("commit", session))

    async def rollback(session: object) -> None:
        calls.append(("rollback", session))

    async with async_transaction_scope(
        AsyncSession,
        commit=commit,
        rollback=rollback,
    ) as session:
        assert get_session() is session

    assert calls == [("commit", session)]


@pytest.mark.asyncio
async def test_async_transaction_scope_rollback_callback() -> None:
    calls = []

    async def rollback(session: object) -> None:
        calls.append(("rollback", session))

    with pytest.raises(RuntimeError):
        async with async_transaction_scope(AsyncSession, rollback=rollback) as session:
            assert get_session() is session
            raise RuntimeError("boom")

    assert calls == [("rollback", session)]


@pytest.mark.asyncio
async def test_async_transaction_scope_without_commit_method() -> None:
    async with async_transaction_scope(AsyncSessionNoCommit) as session:
        assert get_session() is session

    assert session.rolled_back is False
    assert session.closed is True


@pytest.mark.asyncio
async def test_async_transaction_scope_without_rollback_method() -> None:
    with pytest.raises(RuntimeError):
        async with async_transaction_scope(AsyncSessionNoRollback) as session:
            assert get_session() is session
            raise RuntimeError("boom")

    assert session.committed is False
    assert session.closed is True


@pytest.mark.asyncio
async def test_async_connection_scope_custom_acquire_release() -> None:
    calls = []
    pool = object()
    connection = Connection()

    async def acquire(value: object) -> object:
        calls.append(("acquire", value))
        return connection

    async def release(value: object, current: object) -> None:
        calls.append(("release", value, current))

    async with async_connection_scope(pool, acquire=acquire, release=release) as current:
        assert current is connection
        assert get_connection() is connection

    assert calls == [("acquire", pool), ("release", pool, connection)]


@pytest.mark.asyncio
async def test_async_connection_scope_pool_connect_putconn() -> None:
    class Pool:
        acquire = None
        release = None

        def __init__(self) -> None:
            self.connection = None
            self.released_conn = None

        def connect(self) -> object:
            self.connection = Connection()
            return self.connection

        def putconn(self, connection: object) -> None:
            self.released_conn = connection

    pool = Pool()
    async with async_connection_scope(pool) as connection:
        assert get_connection() is connection

    assert pool.connection is connection
    assert pool.released_conn is connection


class _Plain(Exception):
    """An exception that no built-in family holds."""


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "error",
    [_Plain("p"), ContractError("c"), asyncio.CancelledError()],
    ids=["plain", "framework", "cancelled"],
)
async def test_async_transaction_scope_rolls_back_on_every_exception(
    error: BaseException,
) -> None:
    with pytest.raises(type(error)):
        async with async_transaction_scope(AsyncSession) as session:
            raise error

    assert (session.committed, session.rolled_back, session.closed) == (False, True, True)
