"""Tests for scripts.maintenance.run_temporal_worker."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from types import SimpleNamespace

from scripts.maintenance import run_temporal_worker as module

# ============================================================================
# Tests
# ============================================================================


def test_normalize_command_accepts_sequence() -> None:
    payload = module._normalize_command(['python', '-m', 'x'])  # noqa: SLF001
    assert payload == ['python', '-m', 'x']


def test_normalize_command_rejects_empty() -> None:
    payload = module._normalize_command('   ')  # noqa: SLF001
    assert payload == []


def test_truncate_appends_marker_when_needed() -> None:
    text = 'a' * 30
    output = module._truncate(text, limit=10)  # noqa: SLF001
    assert output.startswith('a' * 10)
    assert '...[truncated]...' in output


def test_run_shell_command_activity_impl_timeout(monkeypatch, tmp_path) -> None:
    monkeypatch.setitem(module._WORKER_RUNTIME, 'work_root', tmp_path)  # noqa: SLF001
    monkeypatch.setitem(module._WORKER_RUNTIME, 'activity_timeout_seconds', 60)  # noqa: SLF001
    monkeypatch.setitem(module._WORKER_RUNTIME, 'execution_result_char_limit', 3000)  # noqa: SLF001

    def _fake_run_command(*_args, **_kwargs):
        raise subprocess.TimeoutExpired(cmd=['python', '-V'], timeout=60, output='out', stderr='err')

    monkeypatch.setattr(module, 'run_command', _fake_run_command)
    payload = {'command': ['python', '-V']}
    result = module._run_shell_command_activity_impl(payload)  # noqa: SLF001
    assert result['status'] == 'failed'
    assert result['reason'] == 'command_timed_out'
    assert int(result['exit_code']) == 124
    assert bool(result['timed_out']) is True


def test_run_shell_command_activity_impl_failed_reason(monkeypatch, tmp_path) -> None:
    monkeypatch.setitem(module._WORKER_RUNTIME, 'work_root', tmp_path)  # noqa: SLF001
    monkeypatch.setitem(module._WORKER_RUNTIME, 'activity_timeout_seconds', 60)  # noqa: SLF001
    monkeypatch.setitem(module._WORKER_RUNTIME, 'execution_result_char_limit', 3000)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        'run_command',
        lambda *_args, **_kwargs: SimpleNamespace(returncode=2, stdout='oops', stderr='err'),
    )
    payload = {'command': ['python', '-V']}
    result = module._run_shell_command_activity_impl(payload)  # noqa: SLF001
    assert result['status'] == 'failed'
    assert result['reason'] == 'command_failed'
    assert int(result['exit_code']) == 2
    assert bool(result['timed_out']) is False
