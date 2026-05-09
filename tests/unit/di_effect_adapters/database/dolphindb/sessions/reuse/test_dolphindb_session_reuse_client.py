"""Tests for the DolphinDB session-reuse client."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.dolphindb.sessions.reuse.client import DolphinDbSessionReuseClient
from di_effect_adapters.database.dolphindb.sessions.reuse.pool import DolphinDbSessionReusePool
from di_effect_stdlib.resources.resolver import resolve_resource_path
from tests.unit.di_effect_adapters.database.dolphindb.helpers.config import DDB_RESOURCE_URI
from tests.unit.di_effect_adapters.database.dolphindb.helpers.config import (
    build_ddb_session_reuse_config,
)
from tests.unit.di_effect_adapters.database.dolphindb.helpers.stubs import RunFileSession

# ============================================================================
# Tests
# ============================================================================


def test_dolphindb_session_reuse_client_runs_script() -> None:
    session = RunFileSession()

    def factory() -> object:
        return session

    pool = DolphinDbSessionReusePool(
        build_ddb_session_reuse_config('ddb://localhost', max_size=1),
        session_factory=factory,
    )
    try:
        client = DolphinDbSessionReuseClient(pool)
        resolved_path = str(resolve_resource_path(DDB_RESOURCE_URI, resource_type='ddb'))

        result = client.run_script(DDB_RESOURCE_URI, {'src': 'orders'})

        assert result == 'ok'
        assert session.calls == [('runFile', resolved_path, {'src': 'orders'})]
    finally:
        pool.close()
