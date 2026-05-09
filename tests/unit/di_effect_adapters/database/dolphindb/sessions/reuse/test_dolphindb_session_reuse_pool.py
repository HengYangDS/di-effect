"""Tests for DolphinDB session reuse."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_adapters.database.resource_pool as pool_module
from di_effect_adapters.database.dolphindb.config.connection.connect import DdbConnectOptions
from di_effect_adapters.database.dolphindb.config.connection.endpoint import DdbEndpoint
from di_effect_adapters.database.dolphindb.sessions.reuse.pool import DolphinDbSessionReusePool
from tests.unit.di_effect_adapters.database.dolphindb.helpers.config import (
    build_ddb_connection_config,
)
from tests.unit.di_effect_adapters.database.dolphindb.helpers.config import (
    build_ddb_session_reuse_config,
)
from tests.unit.di_effect_adapters.database.dolphindb.helpers.stubs import KeywordModule
from tests.unit.di_effect_adapters.database.dolphindb.helpers.stubs import RecordingSession

# ============================================================================
# Tests
# ============================================================================


def test_dolphindb_session_reuse_pool_reuses_sessions() -> None:
    created = []

    def factory() -> object:
        session = RecordingSession()
        created.append(session)
        return session

    pool = DolphinDbSessionReusePool(
        build_ddb_session_reuse_config('ddb://localhost', max_size=2),
        session_factory=factory,
    )
    try:
        first = pool.acquire()
        pool.release(first)
        second = pool.acquire()

        assert second is first
        pool.release(second)
        assert len(created) == 1
    finally:
        pool.close()


def test_dolphindb_session_reuse_pool_refreshes_after_keepalive(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = [0.0]
    monkeypatch.setattr(pool_module.time, 'time', lambda: now[0])

    created = []

    def factory() -> object:
        session = RecordingSession()
        created.append(session)
        return session

    pool = DolphinDbSessionReusePool(
        build_ddb_session_reuse_config('ddb://localhost', max_size=1, keepalive_s=1.0),
        session_factory=factory,
    )
    try:
        first = pool.acquire()
        pool.release(first)
        now[0] = 2.0
        second = pool.acquire()

        assert second is not first
        pool.release(second)
        assert len(created) == 2
    finally:
        pool.close()


def test_dolphindb_session_reuse_pool_accepts_session_config() -> None:
    pool = DolphinDbSessionReusePool(
        build_ddb_connection_config(
            'ddb://localhost:8848',
            user='user',
            connect=DdbConnectOptions(startup='go'),
        ),
        module=KeywordModule(),
    )
    try:
        session = pool.acquire()

        assert session.connected['startup'] == 'go'

        pool.release(session)
    finally:
        pool.close()


def test_dolphindb_session_reuse_pool_accepts_endpoint_input() -> None:
    pool = DolphinDbSessionReusePool(
        DdbEndpoint('ddb://localhost:8848', user='user'),
        module=KeywordModule(),
    )
    try:
        session = pool.acquire()

        assert session.connected['host'] == 'localhost'
        assert session.connected['port'] == 8848
        assert session.connected['userid'] == 'user'

        pool.release(session)
    finally:
        pool.close()


def test_dolphindb_session_reuse_pool_properties_and_session_scope() -> None:
    def factory() -> object:
        return RecordingSession()

    pool = DolphinDbSessionReusePool(
        build_ddb_session_reuse_config('ddb://localhost', max_size=2, keepalive_s=0.5),
        session_factory=factory,
    )
    try:
        assert pool.max_size == 2
        assert pool.keepalive_s == 0.5
        with pool.session_scope() as session:
            assert isinstance(session, RecordingSession)
    finally:
        pool.close()
