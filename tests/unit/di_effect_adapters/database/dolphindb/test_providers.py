"""Tests for DolphinDB injection providers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.dolphindb.providers import dolphindb_client
from di_effect_adapters.database.dolphindb.providers import dolphindb_session_reuse_client
from di_effect_adapters.database.dolphindb.providers import dolphindb_session_reuse_pool
from di_effect_adapters.database.dolphindb.sessions.reuse.client import DolphinDbSessionReuseClient
from di_effect_adapters.database.dolphindb.sessions.reuse.pool import DolphinDbSessionReusePool
from di_effect_adapters.database.dolphindb.sessions.wrapper import DolphinDbSession
from di_effect_core.injector.variants.core import Injector
from tests.unit.di_effect_adapters.database.dolphindb.helpers.config import (
    build_ddb_connection_config,
)
from tests.unit.di_effect_adapters.database.dolphindb.helpers.config import (
    build_ddb_session_reuse_config,
)
from tests.unit.di_effect_adapters.database.dolphindb.helpers.stubs import RecordingSession

# ============================================================================
# Tests
# ============================================================================


def test_dolphindb_client_provider_returns_wrapper() -> None:
    injector = Injector()

    result = injector.run(
        dolphindb_client,
        configuration=build_ddb_connection_config('ddb://localhost'),
    )

    client = result.unwrap()
    assert isinstance(client, DolphinDbSession)


def test_dolphindb_session_reuse_pool_provider_returns_pool() -> None:
    injector = Injector()

    result = injector.run(
        dolphindb_session_reuse_pool,
        configuration=build_ddb_session_reuse_config('ddb://localhost'),
    )

    pool = result.unwrap()
    assert isinstance(pool, DolphinDbSessionReusePool)
    pool.close()


def test_dolphindb_session_reuse_client_provider_returns_client() -> None:
    pool = DolphinDbSessionReusePool(
        build_ddb_session_reuse_config('ddb://localhost', max_size=1),
        session_factory=RecordingSession,
    )
    try:
        injector = Injector()
        result = injector.run(dolphindb_session_reuse_client, pool=pool)

        client = result.unwrap()
        assert isinstance(client, DolphinDbSessionReuseClient)
    finally:
        pool.close()
