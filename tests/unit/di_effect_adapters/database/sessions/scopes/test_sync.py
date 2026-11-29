"""Tests for sync database-session scopes."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.sessions.request.lookup import get_connection
from di_effect_adapters.database.sessions.request.lookup import get_session
from di_effect_adapters.database.sessions.request.sync_bindings import connection_scope
from di_effect_adapters.database.sessions.request.sync_bindings import session_scope
from di_effect_adapters.database.sessions.request.sync_bindings import transaction_scope
from di_effect_core.exceptions.configuration.violation import ContractError
from di_effect_core.keys.core import NameKey
from di_effect_core.scope.manager import ScopeManager
from tests._database_session_doubles import Connection
from tests._database_session_doubles import NoCloseSession
from tests._database_session_doubles import Session
from tests._database_session_doubles import SessionNoCommit
from tests._database_session_doubles import SessionNoRollback

# ============================================================================
# Tests
# ============================================================================


def test_session_scope_binds_and_closes() -> None:
    with session_scope(Session) as session:
        assert get_session() is session
        ScopeManager.set_request_instance(NameKey("extra"), "value")
        assert ScopeManager.get_request_instance(NameKey("extra")) == "value"

    assert session.closed is True
    assert get_session() is None


def test_session_scope_custom_close() -> None:
    calls = []

    def close(session: object) -> None:
        calls.append(session)

    with session_scope(Session, close=close) as session:
        assert get_session() is session

    assert calls == [session]


def test_session_scope_without_close_method() -> None:
    with session_scope(NoCloseSession) as session:
        assert get_session() is session

    assert get_session() is None


def test_transaction_scope_commit_and_close() -> None:
    with transaction_scope(Session) as session:
        assert get_session() is session

    assert session.committed is True
    assert session.rolled_back is False
    assert session.closed is True


def test_transaction_scope_rollback_on_error() -> None:
    with pytest.raises(RuntimeError), transaction_scope(Session) as session:
        assert get_session() is session
        raise RuntimeError("boom")

    assert session.committed is False
    assert session.rolled_back is True
    assert session.closed is True


def test_transaction_scope_custom_commit_rollback() -> None:
    calls = []

    def commit(session: object) -> None:
        calls.append(("commit", session))

    def rollback(session: object) -> None:
        calls.append(("rollback", session))

    with transaction_scope(
        Session,
        commit=commit,
        rollback=rollback,
    ) as session:
        assert get_session() is session

    assert calls == [("commit", session)]


def test_transaction_scope_rollback_callback() -> None:
    calls = []

    def rollback(session: object) -> None:
        calls.append(("rollback", session))

    with (
        pytest.raises(RuntimeError),
        transaction_scope(
            Session,
            rollback=rollback,
        ) as session,
    ):
        assert get_session() is session
        raise RuntimeError("boom")

    assert calls == [("rollback", session)]


def test_transaction_scope_without_commit_method() -> None:
    with transaction_scope(SessionNoCommit) as session:
        assert get_session() is session

    assert session.rolled_back is False
    assert session.closed is True


def test_transaction_scope_without_rollback_method() -> None:
    with pytest.raises(RuntimeError), transaction_scope(SessionNoRollback) as session:
        assert get_session() is session
        raise RuntimeError("boom")

    assert session.committed is False
    assert session.closed is True


def test_connection_scope_custom_acquire_release() -> None:
    calls = []
    pool = object()
    connection = Connection()

    def acquire(value: object) -> object:
        calls.append(("acquire", value))
        return connection

    def release(value: object, current: object) -> None:
        calls.append(("release", value, current))

    with connection_scope(
        pool,
        acquire=acquire,
        release=release,
    ) as current:
        assert current is connection
        assert get_connection() is connection

    assert get_connection() is None
    assert calls == [("acquire", pool), ("release", pool, connection)]


def test_connection_scope_pool_acquire_release() -> None:
    class Pool:
        def __init__(self) -> None:
            self.acquired = False
            self.released = False
            self.released_conn = None

        def acquire(self) -> object:
            self.acquired = True
            return Connection()

        def release(self, connection: object) -> None:
            self.released = True
            self.released_conn = connection

    pool = Pool()
    with connection_scope(pool) as connection:
        assert get_connection() is connection

    assert pool.acquired is True
    assert pool.released is True
    assert pool.released_conn is connection


class _Plain(Exception):
    """An exception that no built-in family holds."""


@pytest.mark.parametrize(
    "error",
    [_Plain("p"), ContractError("c"), KeyboardInterrupt()],
    ids=["plain", "framework", "base"],
)
def test_transaction_scope_rolls_back_on_every_exception(error: BaseException) -> None:
    with pytest.raises(type(error)), transaction_scope(Session) as session:
        raise error

    assert (session.committed, session.rolled_back, session.closed) == (False, True, True)
