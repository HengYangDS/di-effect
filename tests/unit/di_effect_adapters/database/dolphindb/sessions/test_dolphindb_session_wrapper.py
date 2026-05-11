"""Tests for the DolphinDB session wrapper."""

# ============================================================================
# Imports
# ============================================================================

import pytest

from di_effect_adapters.database.dolphindb.config.connection.endpoint import DdbEndpoint
from di_effect_adapters.database.dolphindb.sessions.wrapper import DolphinDbSession
from di_effect_stdlib.resources.resolver import resolve_resource_path
from tests.unit.di_effect_adapters.database.dolphindb.helpers.config import DDB_RESOURCE_URI
from tests.unit.di_effect_adapters.database.dolphindb.helpers.stubs import RunFileSession

# ============================================================================
# Tests
# ============================================================================


def test_dolphindb_session_wrapper_runs_script() -> None:
    session = RunFileSession()
    wrapper = DolphinDbSession('ddb://localhost', session=session)
    resolved_path = str(resolve_resource_path(DDB_RESOURCE_URI, resource_type='ddb'))

    result = wrapper.run_script(DDB_RESOURCE_URI, {'k': 1})

    assert result == 'ok'
    assert session.calls == [('runFile', resolved_path, {'k': 1})]


def test_dolphindb_session_wrapper_accepts_endpoint_object() -> None:
    wrapper = DolphinDbSession(
        DdbEndpoint('ddb://localhost:8848', user='user'),
        session=RunFileSession(),
    )

    assert wrapper._config.endpoint.address == 'ddb://localhost:8848'
    assert wrapper._config.endpoint.user == 'user'


def test_dolphindb_session_wrapper_run_inline_requires_result() -> None:
    class _RunNone:
        def run(self, _script: object, _params: object = None) -> None:
            return None

    wrapper = DolphinDbSession('ddb://localhost', session=_RunNone())

    with pytest.raises(RuntimeError, match='did not return a result'):
        wrapper.run_inline('1 + 1')


def test_dolphindb_session_wrapper_run_inline() -> None:
    class _RunOk:
        def run(self, _script: object, _params: object = None) -> str:
            return 'ok'

    wrapper = DolphinDbSession('ddb://localhost', session=_RunOk())

    assert wrapper.run_inline('1 + 1') == 'ok'
