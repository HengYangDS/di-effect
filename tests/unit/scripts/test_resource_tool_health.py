"""Tests for scripts.generate.resource_tool_health."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

from scripts.generate import resource_tool_health as module

# ============================================================================
# Tests
# ============================================================================


def test_run_health_checks_runs_all_commands_on_success(monkeypatch):
    calls = []
    lines = []

    def _fake_run(command, *, check):  # noqa: ANN001
        calls.append((command, check))
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr(module, 'run_command', _fake_run)
    code = module._run_health_checks(  # noqa: SLF001
        python_executable='python',
        emit=lines.append,
    )
    assert code == 0
    assert len(calls) == 4
    assert all(check is False for _command, check in calls)
    assert lines[-1] == 'Resource health check passed.'


def test_run_health_checks_stops_on_first_failure(monkeypatch):
    calls = []
    lines = []
    return_codes = [0, 3, 0, 0]

    def _fake_run(command, *, check):  # noqa: ANN001
        calls.append((command, check))
        return SimpleNamespace(returncode=return_codes[len(calls) - 1])

    monkeypatch.setattr(module, 'run_command', _fake_run)
    code = module._run_health_checks(  # noqa: SLF001
        python_executable='python',
        emit=lines.append,
    )
    assert code == 3
    assert len(calls) == 2
    assert lines[-1] == 'FAILED: schema check'
