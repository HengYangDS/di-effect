"""Tests for scripts.maintenance.manage_autonomy_service."""

# ============================================================================
# Imports
# ============================================================================

import json
from types import SimpleNamespace

from scripts.maintenance import manage_autonomy_service as service

# ============================================================================
# Tests
# ============================================================================


def test_run_status_writes_report(monkeypatch, tmp_path):
    monkeypatch.setattr(service, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(service, '_run_scheduler_action', lambda **_kwargs: 0)
    monkeypatch.setattr(
        service,
        '_scheduler_status',
        lambda **_kwargs: {'running': True, 'healthy': True, 'lock_pid': 1234},
    )
    args = SimpleNamespace(
        action='status',
        scheduler_args='--profile daily',
        python_executable='',
        platform='auto',
        report_path='var/artifacts/autonomy/autonomy_service_report.json',
        max_heartbeat_age_seconds=300,
        require_running=False,
        require_healthy=False,
        require_orphan_free=True,
        require_startup=False,
        strict_audit=False,
        cleanup_mcp=False,
        force=True,
    )
    code = service._run(args)  # noqa: SLF001
    assert code == 0
    report = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'autonomy_service_report.json'
    payload = json.loads(report.read_text(encoding='utf-8'))
    assert payload['action'] == 'status'
    assert payload['status']['healthy'] is True


def test_run_doctor_reports_issues(monkeypatch, tmp_path):
    monkeypatch.setattr(service, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        service,
        '_run_doctor',
        lambda **_kwargs: {
            'exit_code': 1,
            'issues': ['scheduler_not_running'],
            'scheduler_status': {'running': False, 'healthy': False},
            'startup_check_exit_code': 0,
            'audit_exit_code': 0,
            'mcp_cleanup': {'exit_code': 0, 'targets': 0},
        },
    )
    args = SimpleNamespace(
        action='doctor',
        scheduler_args='--profile daily',
        python_executable='',
        platform='auto',
        report_path='var/artifacts/autonomy/autonomy_service_report.json',
        max_heartbeat_age_seconds=300,
        require_running=True,
        require_healthy=True,
        require_orphan_free=True,
        require_startup=False,
        strict_audit=False,
        cleanup_mcp=False,
        force=True,
    )
    code = service._run(args)  # noqa: SLF001
    assert code == 1


def test_mcp_cleanup_dry_run(monkeypatch):
    monkeypatch.setattr(
        service.cleanup_mcp_memory_processes, '_list_processes', lambda: [(101, 'memory-mcp')]
    )  # noqa: SLF001
    monkeypatch.setattr(
        service.cleanup_mcp_memory_processes,
        '_collect_target_pids',
        lambda _processes, _pid: [101],
    )  # noqa: SLF001
    result = service._mcp_cleanup(clean=False)  # noqa: SLF001
    assert result['exit_code'] == 0
    assert result['targets'] == 1
    assert result['cleaned'] is False


def test_read_audit_snapshot_returns_unmanaged_findings(monkeypatch, tmp_path):
    monkeypatch.setattr(service, 'repo_root', lambda: tmp_path)
    report = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'process_lifecycle_audit.json'
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(
        json.dumps(
            {
                'metrics': {'total_findings': 2, 'unmanaged_high': 0},
                'findings': [
                    {'path': 'a.py', 'line': 3, 'signal': 'popen_call', 'severity': 'low'},
                    {
                        'path': 'b.py',
                        'line': 9,
                        'signal': 'detached_spawn',
                        'severity': 'high',
                        'managed': True,
                    },
                ],
            },
            ensure_ascii=True,
        ),
        encoding='utf-8',
    )
    snapshot = service._read_audit_snapshot(  # noqa: SLF001
        SimpleNamespace(output_json_path='var/artifacts/autonomy/process_lifecycle_audit.json')
    )
    assert snapshot['available'] is True
    assert snapshot['metrics']['total_findings'] == 2
    assert snapshot['unmanaged_findings'][0]['path'] == 'a.py'


def test_run_doctor_flags_orphans_when_required(monkeypatch):
    monkeypatch.setattr(
        service,
        '_scheduler_status',
        lambda **_kwargs: {'running': True, 'healthy': False, 'orphan_count': 2},
    )
    monkeypatch.setattr(service, '_run_startup_action', lambda **_kwargs: 0)
    monkeypatch.setattr(service.audit_process_lifecycle, '_run', lambda _args: 0)  # noqa: SLF001
    monkeypatch.setattr(service, '_read_audit_snapshot', lambda _args: {'available': False})
    monkeypatch.setattr(
        service, '_mcp_cleanup', lambda clean: {'exit_code': 0, 'targets': 0, 'cleaned': clean}
    )  # noqa: ARG005
    doctor = service._run_doctor(  # noqa: SLF001
        platform='auto',
        scheduler_args='--profile daily',
        python_executable='',
        max_heartbeat_age_seconds=300,
        require_running=True,
        require_healthy=False,
        require_orphan_free=True,
        require_startup=False,
        strict_audit=False,
        cleanup_mcp=False,
    )
    assert doctor['exit_code'] == 1
    assert 'scheduler_orphan_processes_detected' in doctor['issues']


def test_inspect_legacy_windows_scheduler_tasks_detects_prefixed_entries(monkeypatch):
    monkeypatch.setattr(service.os, 'name', 'nt', raising=False)

    class _Result:
        returncode = 0
        stdout = '"\\\\di-effect-autonomous-poll","Ready"\n"\\\\SomeOtherTask","Ready"\n'
        stderr = ''

    monkeypatch.setattr(service, 'run_command', lambda *args, **kwargs: _Result())  # noqa: ARG005
    snapshot = service._inspect_legacy_windows_scheduler_tasks()  # noqa: SLF001
    assert snapshot['supported'] is True
    assert snapshot['query_exit_code'] == 0
    assert 'di-effect-autonomous-poll' in snapshot['detected']


def test_run_doctor_flags_legacy_windows_scheduler_tasks(monkeypatch):
    monkeypatch.setattr(
        service,
        '_scheduler_status',
        lambda **_kwargs: {'running': True, 'healthy': True, 'orphan_count': 0},
    )
    monkeypatch.setattr(service, '_run_startup_action', lambda **_kwargs: 0)
    monkeypatch.setattr(service.audit_process_lifecycle, '_run', lambda _args: 0)  # noqa: SLF001
    monkeypatch.setattr(service, '_read_audit_snapshot', lambda _args: {'available': False})
    monkeypatch.setattr(
        service,
        '_mcp_cleanup',
        lambda clean: {'exit_code': 0, 'targets': 0, 'cleaned': clean},  # noqa: ARG005
    )
    monkeypatch.setattr(
        service,
        '_inspect_legacy_windows_scheduler_tasks',
        lambda: {
            'supported': True,
            'prefix': 'di-effect-autonomous-',
            'query_exit_code': 0,
            'query_error': '',
            'detected': ['di-effect-autonomous-poll'],
        },
    )
    doctor = service._run_doctor(  # noqa: SLF001
        platform='auto',
        scheduler_args='--profile daily',
        python_executable='',
        max_heartbeat_age_seconds=300,
        require_running=True,
        require_healthy=True,
        require_orphan_free=True,
        require_startup=False,
        strict_audit=False,
        cleanup_mcp=False,
    )
    assert doctor['exit_code'] == 1
    assert 'legacy_windows_scheduler_tasks_detected' in doctor['issues']


def test_run_recover_fails_when_legacy_scheduler_cleanup_fails(monkeypatch):
    monkeypatch.setattr(service, '_run_scheduler_action', lambda **_kwargs: 0)
    monkeypatch.setattr(service, '_mcp_cleanup', lambda clean: {'exit_code': 0, 'cleaned': clean})  # noqa: ARG005
    monkeypatch.setattr(
        service,
        '_disable_legacy_windows_scheduler_tasks',
        lambda: {'exit_code': 1, 'failed': ['di-effect-autonomous-poll']},
    )
    recover = service._run_recover(  # noqa: SLF001
        platform='auto',
        scheduler_args='--profile daily',
        python_executable='',
        max_heartbeat_age_seconds=300,
        require_running=True,
        require_healthy=True,
        require_orphan_free=True,
        require_startup=False,
        cleanup_mcp=False,
        force=True,
    )
    assert recover['exit_code'] == 1
    assert 'legacy_windows_scheduler_task_disable_failed' in recover['issues']
