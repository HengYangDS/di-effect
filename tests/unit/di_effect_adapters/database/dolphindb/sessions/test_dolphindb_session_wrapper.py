"""Tests for the DolphinDB session wrapper."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_adapters.database.dolphindb.config.connection.endpoint import DdbEndpoint
from di_effect_adapters.database.dolphindb.sessions.wrapper import DolphinDbSession
from di_effect_stdlib.resources.resolver import resolve_resource_path
from tests._dolphindb_config_builders import DDB_RESOURCE_URI
from tests._dolphindb_session_doubles import RecordingSession

# ============================================================================
# Tests
# ============================================================================


def test_dolphindb_session_wrapper_runs_script() -> None:
    session = RecordingSession()
    wrapper = DolphinDbSession("ddb://localhost", session=session)
    script = resolve_resource_path(DDB_RESOURCE_URI, resource_type="ddb").read_text(
        encoding="utf-8"
    )

    result = wrapper.run_script(DDB_RESOURCE_URI, {"k": 1})

    assert result == "ok"
    assert session.calls == [
        ("upload", {"params": {"k": 1}}),
        ("run", script),
        ("run", "undef(`params)"),
    ]


def test_dolphindb_session_wrapper_accepts_endpoint_object() -> None:
    wrapper = DolphinDbSession(
        DdbEndpoint("ddb://localhost:8848", user="user"),
        session=RecordingSession(),
    )

    assert wrapper._config.endpoint.address == "ddb://localhost:8848"
    assert wrapper._config.endpoint.user == "user"


def test_dolphindb_session_wrapper_run_inline_without_a_result_succeeds() -> None:
    class _RunNone:
        def run(self, _script: object) -> None:
            return None

    wrapper = DolphinDbSession("ddb://localhost", session=_RunNone())

    assert wrapper.run_inline("x = 1") is None


def test_dolphindb_session_wrapper_run_inline() -> None:
    class _RunOk:
        def run(self, _script: object, _params: object = None) -> str:
            return "ok"

    wrapper = DolphinDbSession("ddb://localhost", session=_RunOk())

    assert wrapper.run_inline("1 + 1") == "ok"
