"""Tests for DolphinDB script execution."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

from di_effect_adapters.database.dolphindb.script import run_dolphindb_script
from di_effect_stdlib.resources.resolver import resolve_resource_path
from tests.unit.di_effect_adapters.database.dolphindb.helpers.config import DDB_RESOURCE_URI
from tests.unit.di_effect_adapters.database.dolphindb.helpers.stubs import NoRunSession
from tests.unit.di_effect_adapters.database.dolphindb.helpers.stubs import RecordingSession
from tests.unit.di_effect_adapters.database.dolphindb.helpers.stubs import RunFileNoParamsSession
from tests.unit.di_effect_adapters.database.dolphindb.helpers.stubs import RunFileSession

# ============================================================================
# Tests
# ============================================================================


def test_run_dolphindb_script_prefers_run_file() -> None:
    session = RunFileSession()
    resolved_path = str(resolve_resource_path(DDB_RESOURCE_URI, resource_type='ddb'))

    result = run_dolphindb_script(session, DDB_RESOURCE_URI, {'src': 'orders'})

    assert result == 'ok'
    assert session.calls == [('runFile', resolved_path, {'src': 'orders'})]


def test_run_dolphindb_script_handles_params_fallback() -> None:
    session = RunFileNoParamsSession()
    resolved_path = str(resolve_resource_path(DDB_RESOURCE_URI, resource_type='ddb'))

    result = run_dolphindb_script(session, DDB_RESOURCE_URI, {'src': 'orders'})

    assert result == 'ok'
    assert session.calls == [('runFile', resolved_path)]


def test_run_dolphindb_script_handles_empty_params() -> None:
    session = RunFileNoParamsSession()
    resolved_path = str(resolve_resource_path(DDB_RESOURCE_URI, resource_type='ddb'))

    result = run_dolphindb_script(session, DDB_RESOURCE_URI, {})

    assert result == 'ok'
    assert session.calls == [('runFile', resolved_path)]


def test_run_dolphindb_script_uses_run_inline(tmp_path: Path) -> None:
    session = RecordingSession()
    script_path = tmp_path / 'derive.dos'
    script_path.write_text('1 + 1', encoding='utf-8')

    result = run_dolphindb_script(session, str(script_path), {'k': 1})

    assert result == 'ok'
    assert session.calls
    assert session.calls[0][0] == 'run'
    assert session.calls[0][1] == '1 + 1'


def test_run_dolphindb_script_requires_run_handler(tmp_path: Path) -> None:
    session = NoRunSession()
    script_path = tmp_path / 'derive.dos'
    script_path.write_text('1 + 1', encoding='utf-8')

    with pytest.raises(AttributeError):
        run_dolphindb_script(session, str(script_path))


def test_run_dolphindb_script_requires_result(tmp_path: Path) -> None:
    class _RunFileNone:
        def runFile(self, _path: object, _params: object = None) -> None:  # noqa: N802
            return None

    session = _RunFileNone()
    script_path = tmp_path / 'derive.dos'
    script_path.write_text('1 + 1', encoding='utf-8')

    with pytest.raises(RuntimeError, match='did not return a result'):
        run_dolphindb_script(session, str(script_path), {'k': 1})


def test_run_dolphindb_script_inline_requires_result(tmp_path: Path) -> None:
    class _RunInlineNone:
        def run(self, _script: object, _params: object = None) -> None:
            return None

    session = _RunInlineNone()
    script_path = tmp_path / 'derive.dos'
    script_path.write_text('1 + 1', encoding='utf-8')

    with pytest.raises(RuntimeError, match='did not return a result'):
        run_dolphindb_script(session, str(script_path), {'k': 1})
