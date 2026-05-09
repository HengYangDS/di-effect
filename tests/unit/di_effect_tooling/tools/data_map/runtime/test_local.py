"""Tests for di_effect_tooling.tools.data_map.runtime.local."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.tools.data_map.runtime.local as module
from tests._factories import capture_run_local_prepared_command
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_run_prepares_cli_args_before_dispatch(monkeypatch: pytest.MonkeyPatch) -> None:
    calls = {}
    ctx = TestNamespace()

    monkeypatch.setattr(
        module,
        'run_local_prepared_command',
        capture_run_local_prepared_command(calls, return_code=19),
    )

    code = module.run(
        ctx=ctx,
        datasets='prices,positions',
        health_template='config/health_template.json',
        health_out='var/tools/data_map/health_overrides.json',
        out_dir='var/tools/data_map',
        skip_overrides=True,
        skip_snapshot=False,
        serve=False,
        host='127.0.0.1',
        port=8100,
        reload=True,
        data_map_path='var/tools/data_map/data_map.json',
        config_path='tooling.toml',
        config_section='command.kernel',
        log_json=True,
    )

    assert code == 19
    assert calls['runner'] is module._run  # noqa: SLF001
    assert calls['command_locals']['ctx'] is ctx
    assert calls['command_locals']['config_path'] == 'tooling.toml'
    assert calls['command_locals']['config_section'] == 'command.kernel'
    assert calls['command_locals']['log_json'] is True
    assert calls['command_locals']['datasets'] == 'prices,positions'
    assert calls['command_locals']['skip_overrides'] is True
    assert calls['command_locals']['host'] == '127.0.0.1'
    assert calls['command_locals']['port'] == 8100
    assert calls['command_locals']['reload'] is True
