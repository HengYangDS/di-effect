"""Tests for the DolphinDB session-reuse client."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.dolphindb import script as runner
from di_effect_adapters.database.dolphindb.sessions.reuse.client import DolphinDbSessionReuseClient
from di_effect_adapters.database.dolphindb.sessions.reuse.pool import DolphinDbSessionReusePool
from di_effect_stdlib.resources.resolver import resolve_resource_path
from tests._dolphindb_config_builders import DDB_RESOURCE_URI
from tests._dolphindb_config_builders import build_ddb_session_reuse_config
from tests._dolphindb_session_doubles import FakePandasDependency
from tests._dolphindb_session_doubles import RecordingSession

# ============================================================================
# Tests
# ============================================================================


def test_dolphindb_session_reuse_client_runs_script(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(runner, "_PANDAS", FakePandasDependency())
    session = RecordingSession()

    def factory() -> object:
        return session

    pool = DolphinDbSessionReusePool(
        build_ddb_session_reuse_config("ddb://localhost", max_size=1),
        session_factory=factory,
    )
    try:
        client = DolphinDbSessionReuseClient(pool)
        script = resolve_resource_path(DDB_RESOURCE_URI, resource_type="ddb").read_text(
            encoding="utf-8"
        )

        result = client.run_script(DDB_RESOURCE_URI, {"src": "orders"}, data=[{"id": 1}])

        assert result == "ok"
        assert session.calls[0][0] == "upload"
        assert session.calls[0][1]["params"] == {"src": "orders"}
        assert session.calls[0][1]["data"].rows == [{"id": 1}]
        assert session.calls[1:] == [("run", script), ("run", "undef(`params`data)")]
    finally:
        pool.close()
