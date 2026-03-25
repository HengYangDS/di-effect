"""Tests for scripts.maintenance.run_temporal_worker."""

# ============================================================================
# Imports
# ============================================================================

import importlib
import json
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


def test_resolve_string_default_uses_repo_env_fallback(monkeypatch) -> None:
    monkeypatch.delenv('TEMPORAL_WORKER_ADDRESS', raising=False)
    value = module._resolve_string_default(  # noqa: SLF001
        'TEMPORAL_WORKER_ADDRESS',
        'temporal:7233',
        repo_env={'TEMPORAL_WORKER_ADDRESS': 'temporal.internal:8233'},
    )
    assert value == 'temporal.internal:8233'


def test_resolve_int_default_uses_repo_env_fallback(monkeypatch) -> None:
    monkeypatch.delenv('TEMPORAL_WORKER_HEARTBEAT_SECONDS', raising=False)
    value = module._resolve_int_default(  # noqa: SLF001
        'TEMPORAL_WORKER_HEARTBEAT_SECONDS',
        15,
        minimum=5,
        repo_env={'TEMPORAL_WORKER_HEARTBEAT_SECONDS': '20'},
    )
    assert value == 20


def test_run_shell_command_activity_impl_timeout(monkeypatch, tmp_path) -> None:
    monkeypatch.setitem(module._WORKER_RUNTIME, 'work_root', tmp_path)  # noqa: SLF001
    monkeypatch.setitem(module._WORKER_RUNTIME, 'activity_timeout_seconds', 60)  # noqa: SLF001
    monkeypatch.setitem(module._WORKER_RUNTIME, 'execution_result_char_limit', 3000)  # noqa: SLF001

    def _fake_run_command(*_args, **_kwargs):
        raise subprocess.TimeoutExpired(
            cmd=['python', '-V'], timeout=60, output='out', stderr='err'
        )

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


def test_resolve_heartbeat_path_uses_repo_root(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    resolved = module._resolve_heartbeat_path('var/artifacts/autonomy/worker.json')  # noqa: SLF001
    assert resolved == tmp_path / 'var' / 'artifacts' / 'autonomy' / 'worker.json'


def test_write_worker_heartbeat_writes_json(tmp_path) -> None:
    path = tmp_path / 'heartbeat.json'
    module._write_worker_heartbeat(  # noqa: SLF001
        path=path,
        address='temporal:7233',
        namespace='di-effect',
        task_queue='di-effect-command',
        state='running',
    )
    payload = json.loads(path.read_text(encoding='utf-8'))
    assert payload['state'] == 'running'
    assert payload['address'] == 'temporal:7233'
    assert payload['namespace'] == 'di-effect'
    assert payload['task_queue'] == 'di-effect-command'
    assert str(payload['generated_at']).endswith('Z')


def test_build_retryable_failure_exception_for_timeout(monkeypatch) -> None:
    monkeypatch.setattr(module, '_TemporalApplicationError', None)
    exc = module._build_retryable_failure_exception(  # noqa: SLF001
        {'status': 'failed', 'reason': 'command_timed_out'}
    )
    assert isinstance(exc, RuntimeError)
    assert 'retryable workflow failure' in str(exc)


def test_build_retryable_failure_exception_ignores_non_retryable_reason() -> None:
    exc = module._build_retryable_failure_exception(  # noqa: SLF001
        {'status': 'failed', 'reason': 'command_failed'}
    )
    assert exc is None


def test_module_defaults_can_load_worker_env(monkeypatch) -> None:
    monkeypatch.setenv('TEMPORAL_WORKER_ADDRESS', 'temporal.example:7233')
    monkeypatch.setenv('TEMPORAL_NAMESPACE', 'di-effect-dev')
    monkeypatch.setenv('TEMPORAL_TASK_QUEUE', 'di-effect-custom')
    monkeypatch.setenv('TEMPORAL_ACTIVITY_TIMEOUT_SECONDS', '4200')
    monkeypatch.setenv(
        'TEMPORAL_WORKER_HEARTBEAT_PATH',
        'var/artifacts/autonomy/custom_temporal_worker_heartbeat.json',
    )
    monkeypatch.setenv('TEMPORAL_WORKER_HEARTBEAT_SECONDS', '20')
    reloaded = importlib.reload(module)
    try:
        assert reloaded._DEFAULTS.address == 'temporal.example:7233'  # noqa: SLF001
        assert reloaded._DEFAULTS.namespace == 'di-effect-dev'  # noqa: SLF001
        assert reloaded._DEFAULTS.task_queue == 'di-effect-custom'  # noqa: SLF001
        assert reloaded._DEFAULTS.activity_timeout_seconds == 4200  # noqa: SLF001
        assert (  # noqa: SLF001
            reloaded._DEFAULTS.heartbeat_path
            == 'var/artifacts/autonomy/custom_temporal_worker_heartbeat.json'
        )
        assert reloaded._DEFAULTS.heartbeat_seconds == 20  # noqa: SLF001
    finally:
        monkeypatch.delenv('TEMPORAL_WORKER_ADDRESS', raising=False)
        monkeypatch.delenv('TEMPORAL_NAMESPACE', raising=False)
        monkeypatch.delenv('TEMPORAL_TASK_QUEUE', raising=False)
        monkeypatch.delenv('TEMPORAL_ACTIVITY_TIMEOUT_SECONDS', raising=False)
        monkeypatch.delenv('TEMPORAL_WORKER_HEARTBEAT_PATH', raising=False)
        monkeypatch.delenv('TEMPORAL_WORKER_HEARTBEAT_SECONDS', raising=False)
        importlib.reload(reloaded)
