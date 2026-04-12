"""Tests for scripts.maintenance.run_temporal_worker."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from types import SimpleNamespace

from scripts.maintenance import run_temporal_worker as module
from tests._json import load_json_mapping_file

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
    monkeypatch.setitem(
        module._WORKER_RUNTIME, 'runtime_fact_path', tmp_path / 'runtime_facts.jsonl'
    )  # noqa: SLF001
    monkeypatch.setitem(
        module._WORKER_RUNTIME, 'chronicle_path', tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    )  # noqa: SLF001,E501
    captured = []
    monkeypatch.setattr(
        module,
        'append_jsonl_mapping',
        lambda path, payload, **kwargs: captured.append((path, payload, kwargs)),
    )  # noqa: E501

    monkeypatch.setattr(
        module,
        'run_timed_command',
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=124,
            stdout='out',
            stderr='err',
            elapsed=60.0,
            timed_out=True,
        ),
    )
    payload = {'command': ['python', '-V'], 'workflow_id': 'wf-1'}
    result = module._run_shell_command_activity_impl(payload)  # noqa: SLF001
    assert result['status'] == 'failed'
    assert result['reason'] == 'command_timed_out'
    assert int(result['exit_code']) == 124
    assert bool(result['timed_out']) is True
    assert float(result['elapsed_seconds']) == 60.0
    runtime_fact_entries = [
        entry
        for _path, entry, _kwargs in captured
        if entry.get('type') != 'kernel.chronicle' and 'runtime_fact_submitted' in entry
    ]
    chronicle_entries = [
        entry for _path, entry, _kwargs in captured if entry.get('type') == 'kernel.chronicle'
    ]
    assert len(runtime_fact_entries) == 1
    assert len(chronicle_entries) == 1
    assert runtime_fact_entries[0]['runtime_fact_submitted'] is True
    assert runtime_fact_entries[0]['workflow_id'] == 'wf-1'
    assert chronicle_entries[0]['workflow_id'] == 'wf-1'
    assert chronicle_entries[0]['reason'] == 'command_timed_out'


def test_run_shell_command_activity_impl_failed_reason(monkeypatch, tmp_path) -> None:
    monkeypatch.setitem(module._WORKER_RUNTIME, 'work_root', tmp_path)  # noqa: SLF001
    monkeypatch.setitem(module._WORKER_RUNTIME, 'activity_timeout_seconds', 60)  # noqa: SLF001
    monkeypatch.setitem(module._WORKER_RUNTIME, 'execution_result_char_limit', 3000)  # noqa: SLF001
    monkeypatch.setattr(module, 'append_jsonl_mapping', lambda *_args, **_kwargs: None)
    monkeypatch.setattr(
        module,
        'run_timed_command',
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=2,
            stdout='oops',
            stderr='err',
            elapsed=1.25,
            timed_out=False,
        ),
    )
    payload = {'command': ['python', '-V']}
    result = module._run_shell_command_activity_impl(payload)  # noqa: SLF001
    assert result['status'] == 'failed'
    assert result['reason'] == 'command_failed'
    assert int(result['exit_code']) == 2
    assert bool(result['timed_out']) is False


def test_run_shell_command_activity_impl_preserves_temporal_context(monkeypatch, tmp_path) -> None:
    monkeypatch.setitem(module._WORKER_RUNTIME, 'work_root', tmp_path)  # noqa: SLF001
    monkeypatch.setitem(module._WORKER_RUNTIME, 'activity_timeout_seconds', 60)  # noqa: SLF001
    monkeypatch.setitem(module._WORKER_RUNTIME, 'execution_result_char_limit', 3000)  # noqa: SLF001
    monkeypatch.setitem(
        module._WORKER_RUNTIME, 'runtime_fact_path', tmp_path / 'runtime_facts.jsonl'
    )  # noqa: SLF001
    monkeypatch.setitem(
        module._WORKER_RUNTIME, 'chronicle_path', tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    )  # noqa: SLF001,E501
    captured = []
    monkeypatch.setattr(
        module,
        'append_jsonl_mapping',
        lambda path, payload, **kwargs: captured.append((path, payload, kwargs)),
    )  # noqa: E501
    monkeypatch.setattr(
        module,
        'run_timed_command',
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=0,
            stdout='ok',
            stderr='',
            elapsed=2.5,
            timed_out=False,
        ),
    )
    payload = {
        'command': ['python', '-V'],
        'job_name': 'learning_tune',
        'workflow_id': 'wf-1',
        'workflow_name': 'di-effect.learning-tune',
        'schedule_id': 'sched-1',
    }
    result = module._run_shell_command_activity_impl(payload)  # noqa: SLF001
    assert result['status'] == 'success'
    assert result['job_name'] == 'learning-tune'
    assert result['source_job_name'] == 'learning-tune'
    assert result['workflow_id'] == 'wf-1'
    assert result['workflow_name'] == 'di-effect.learning-tune'
    assert result['schedule_id'] == 'sched-1'
    assert float(result['elapsed_seconds']) == 2.5
    runtime_fact_entries = [
        entry
        for _path, entry, _kwargs in captured
        if entry.get('type') != 'kernel.chronicle' and 'runtime_fact_submitted' in entry
    ]
    chronicle_entries = [
        entry for _path, entry, _kwargs in captured if entry.get('type') == 'kernel.chronicle'
    ]
    assert len(runtime_fact_entries) == 1
    assert len(chronicle_entries) == 1
    assert runtime_fact_entries[0]['runtime_fact_submitted'] is True
    assert runtime_fact_entries[0]['workflow_id'] == 'wf-1'
    assert chronicle_entries[0]['job_name'] == 'learning-tune'
    assert chronicle_entries[0]['workflow_id'] == 'wf-1'
    assert chronicle_entries[0]['schedule_id'] == 'sched-1'
    assert chronicle_entries[0]['runtime'] == 'temporal'
    assert chronicle_entries[0]['type'] == 'kernel.chronicle'


def test_run_shell_command_activity_impl_also_appends_shared_chronicle(
    monkeypatch,
    tmp_path,
) -> None:
    runtime_fact_path = tmp_path / 'runtime_facts.jsonl'
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    monkeypatch.setitem(module._WORKER_RUNTIME, 'work_root', tmp_path)  # noqa: SLF001
    monkeypatch.setitem(module._WORKER_RUNTIME, 'activity_timeout_seconds', 60)  # noqa: SLF001
    monkeypatch.setitem(module._WORKER_RUNTIME, 'execution_result_char_limit', 3000)  # noqa: SLF001
    monkeypatch.setitem(module._WORKER_RUNTIME, 'runtime_fact_path', runtime_fact_path)  # noqa: SLF001
    monkeypatch.setitem(module._WORKER_RUNTIME, 'chronicle_path', chronicle_path)  # noqa: SLF001
    captured = []
    monkeypatch.setattr(
        module,
        'append_jsonl_mapping',
        lambda path, payload, **kwargs: captured.append((path, payload, kwargs)),
    )  # noqa: E501
    monkeypatch.setattr(
        module,
        'run_timed_command',
        lambda *_args, **_kwargs: SimpleNamespace(
            returncode=0,
            stdout='ok',
            stderr='',
            elapsed=2.5,
            timed_out=False,
        ),
    )

    module._run_shell_command_activity_impl(  # noqa: SLF001
        {
            'command': ['python', '-V'],
            'job_name': 'learning_tune',
            'workflow_id': 'wf-1',
            'run_id': 'run-1',
            'workflow_name': 'di-effect.learning-tune',
            'schedule_id': 'sched-1',
            'namespace': 'di-effect',
            'task_queue': 'di-effect-command',
            'cycle_stage': 'verify',
        }
    )

    assert [path for path, _payload, _kwargs in captured] == [runtime_fact_path, chronicle_path]
    assert captured[1][1]['type'] == 'kernel.chronicle'
    assert captured[1][1]['runtime'] == 'temporal'
    assert captured[1][1]['workflow_id'] == 'wf-1'
    assert captured[1][1]['run_id'] == 'run-1'
    assert captured[1][1]['event_id'] == 'temporal:wf-1:run-1'
    assert captured[1][1]['runtime_fact_submitted'] is True
    assert captured[1][1]['payload']['runtime_fact']['submitted'] is True


def test_workflow_runtime_payload_attaches_run_id(monkeypatch) -> None:
    class _Info:
        workflow_id = 'wf-runtime'
        run_id = 'run-runtime'

    def _info() -> _Info:
        return _Info()

    monkeypatch.setattr(module, '_temporal_workflow', SimpleNamespace(info=_info))

    payload = module._workflow_runtime_payload({'workflow_id': 'wf-static'})  # noqa: SLF001

    assert payload['workflow_id'] == 'wf-runtime'
    assert payload['run_id'] == 'run-runtime'


def test_resolve_heartbeat_path_uses_repo_root(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    resolved = module._resolve_heartbeat_path('var/artifacts/autonomy/worker.json')  # noqa: SLF001
    assert resolved == tmp_path / 'var' / 'artifacts' / 'autonomy' / 'worker.json'


def test_resolve_chronicle_path_uses_shared_chronicle(monkeypatch, tmp_path) -> None:
    expected = tmp_path / 'primary-checkout' / 'var' / 'system' / 'chronicle.jsonl'
    monkeypatch.setitem(module._WORKER_RUNTIME, 'chronicle_path', 'var/system/chronicle.jsonl')  # noqa: SLF001,E501
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path / 'task-checkout')
    monkeypatch.setattr(
        module.chronicle_runtime, 'resolve_shared_chronicle_file', lambda _root: expected
    )
    resolved = module._resolve_chronicle_path()  # noqa: SLF001
    assert resolved == expected


def test_write_worker_heartbeat_writes_json(tmp_path) -> None:
    path = tmp_path / 'heartbeat.json'
    module._write_worker_heartbeat(  # noqa: SLF001
        path=path,
        address='temporal:7233',
        namespace='di-effect',
        task_queue='di-effect-command',
        state='running',
    )
    payload = load_json_mapping_file(path)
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
