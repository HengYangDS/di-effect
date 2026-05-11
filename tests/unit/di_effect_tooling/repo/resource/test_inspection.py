"""Tests for resource inspection helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.repo.resource.inspection as inspection_module
from tests._namespace import command_result

# ============================================================================
# Tests
# ============================================================================


def test_run_resource_health_checks_runs_all_commands_on_success(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = []
    lines = []
    env = {'PYTHONPATH': 'repo'}

    def _fake_run(command: object, *, cwd: object, env: object, check: object) -> object:  # noqa: ANN001
        calls.append((command, cwd, env, check))
        return command_result()

    monkeypatch.setattr(inspection_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(inspection_module, 'apply_pythonpath', lambda *, root: env)
    monkeypatch.setattr(inspection_module, 'run_command', _fake_run)
    code = inspection_module.run_resource_health_checks(
        python_executable='python',
        emit=lines.append,
    )
    assert code == 0
    di_effect = str(tmp_path / 'di-effect')
    assert calls == [
        (
            [di_effect, 'repo', 'check', 'resources', 'registry', '--check'],
            tmp_path,
            env,
            False,
        ),
        (
            [di_effect, 'resources', 'schema'],
            tmp_path,
            env,
            False,
        ),
        (
            [di_effect, 'resources', 'uris'],
            tmp_path,
            env,
            False,
        ),
        (
            [di_effect, 'resources', 'locations'],
            tmp_path,
            env,
            False,
        ),
    ]
    assert all(check is False for _command, _cwd, _env, check in calls)
    assert lines[-1] == 'Resource health check passed.'


def test_run_resource_health_checks_stops_on_first_failure(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    calls = []
    lines = []
    return_codes = [0, 3, 0, 0]
    env = {'PYTHONPATH': 'repo'}

    def _fake_run(command: object, *, cwd: object, env: object, check: object) -> object:  # noqa: ANN001
        calls.append((command, cwd, env, check))
        return command_result(returncode=return_codes[len(calls) - 1])

    monkeypatch.setattr(inspection_module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(inspection_module, 'apply_pythonpath', lambda *, root: env)
    monkeypatch.setattr(inspection_module, 'run_command', _fake_run)
    code = inspection_module.run_resource_health_checks(
        python_executable='python',
        emit=lines.append,
    )
    assert code == 3
    assert len(calls) == 2
    assert calls[0][1] == tmp_path
    assert calls[0][2] == env
    assert calls[1][1] == tmp_path
    assert calls[1][2] == env
    assert lines[-1] == 'FAILED: schema check'
