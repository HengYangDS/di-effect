"""Tests for scripts.maintenance.manage_autonomy_service."""

# ============================================================================
# Imports
# ============================================================================

import json
from types import SimpleNamespace

from scripts.maintenance import manage_autonomy_service as service

# ============================================================================
# Helpers
# ============================================================================


def _args(**overrides):
    defaults = dict(vars(service._DEFAULTS))  # noqa: SLF001
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


# ============================================================================
# Tests
# ============================================================================


def test_run_status_writes_report(monkeypatch, tmp_path):
    monkeypatch.setattr(service, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        service,
        '_run_temporal_action',
        lambda **_kwargs: {
            'action': 'status',
            'exit_code': 0,
            'issues': [],
            'report_path': str(tmp_path / 'temporal.json'),
            'report': {'summary': {'healthy': True}},
        },
    )
    monkeypatch.setattr(
        service,
        '_scheduler_status',
        lambda **_kwargs: {'running': False, 'healthy': True, 'orphan_count': 0},
    )
    monkeypatch.setattr(
        service,
        '_inspect_windows_scheduler_tasks',
        lambda: {'supported': False, 'query_exit_code': 0, 'detected': []},
    )

    code = service._run(_args(action='status'))  # noqa: SLF001
    assert code == 0

    report = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'autonomy_service_report.json'
    payload = json.loads(report.read_text(encoding='utf-8'))
    assert payload['action'] == 'status'
    assert payload['temporal']['report']['summary']['healthy'] is True


def test_run_doctor_reports_issues(monkeypatch):
    monkeypatch.setattr(
        service,
        '_run_temporal_action',
        lambda **_kwargs: {'exit_code': 1, 'issues': ['required_schedules_missing'], 'report': {}},
    )
    monkeypatch.setattr(
        service,
        '_scheduler_status',
        lambda **_kwargs: {'running': False, 'healthy': True, 'orphan_count': 0},
    )
    monkeypatch.setattr(
        service,
        '_inspect_windows_scheduler_tasks',
        lambda: {'supported': False, 'query_exit_code': 0, 'detected': []},
    )
    monkeypatch.setattr(service.audit_process_lifecycle, '_run', lambda _args: 0)  # noqa: SLF001
    monkeypatch.setattr(service, '_read_audit_snapshot', lambda _args: {'available': False})
    monkeypatch.setattr(service, '_mcp_cleanup', lambda clean: {'exit_code': 0, 'cleaned': clean})

    doctor = service._run_doctor(  # noqa: SLF001
        args=_args(),
        require_running=True,
        require_healthy=True,
        require_orphan_free=True,
        require_startup=False,
        strict_audit=False,
        cleanup_mcp=False,
    )
    assert doctor['exit_code'] == 1
    assert 'temporal_schedule_doctor_failed' in doctor['issues']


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


def test_run_doctor_flags_host_residue_when_required(monkeypatch):
    monkeypatch.setattr(
        service,
        '_run_temporal_action',
        lambda **_kwargs: {'exit_code': 0, 'issues': [], 'report': {}},
    )
    monkeypatch.setattr(
        service,
        '_scheduler_status',
        lambda **_kwargs: {'running': True, 'healthy': False, 'orphan_count': 2},
    )
    monkeypatch.setattr(
        service,
        '_inspect_windows_scheduler_tasks',
        lambda: {
            'supported': True,
            'query_exit_code': 0,
            'detected': ['\\di-effect-autonomous-poll'],
        },
    )
    monkeypatch.setattr(service.audit_process_lifecycle, '_run', lambda _args: 0)  # noqa: SLF001
    monkeypatch.setattr(service, '_read_audit_snapshot', lambda _args: {'available': False})
    monkeypatch.setattr(
        service,
        '_mcp_cleanup',
        lambda clean: {'exit_code': 0, 'targets': 0, 'cleaned': clean},  # noqa: ARG005
    )

    doctor = service._run_doctor(  # noqa: SLF001
        args=_args(),
        require_running=True,
        require_healthy=False,
        require_orphan_free=True,
        require_startup=False,
        strict_audit=False,
        cleanup_mcp=False,
    )
    assert doctor['exit_code'] == 1
    assert 'host_local_scheduler_residue_detected' in doctor['issues']
    assert 'host_windows_scheduler_tasks_detected' in doctor['issues']


def test_run_doctor_flags_process_query_failure(monkeypatch):
    monkeypatch.setattr(
        service,
        '_run_temporal_action',
        lambda **_kwargs: {'exit_code': 0, 'issues': [], 'report': {}},
    )
    monkeypatch.setattr(
        service,
        '_scheduler_status',
        lambda **_kwargs: {
            'running': False,
            'healthy': False,
            'orphan_count': 0,
            'process_query_error': 'No PowerShell host found on PATH.',
        },
    )
    monkeypatch.setattr(
        service,
        '_inspect_windows_scheduler_tasks',
        lambda: {'supported': False, 'query_exit_code': 0, 'detected': []},
    )
    monkeypatch.setattr(service.audit_process_lifecycle, '_run', lambda _args: 0)  # noqa: SLF001
    monkeypatch.setattr(service, '_read_audit_snapshot', lambda _args: {'available': False})
    monkeypatch.setattr(
        service,
        '_mcp_cleanup',
        lambda clean: {'exit_code': 0, 'targets': 0, 'cleaned': clean},  # noqa: ARG005
    )

    doctor = service._run_doctor(  # noqa: SLF001
        args=_args(),
        require_running=False,
        require_healthy=False,
        require_orphan_free=True,
        require_startup=False,
        strict_audit=False,
        cleanup_mcp=False,
    )
    assert doctor['exit_code'] == 1
    assert 'host_process_query_failed' in doctor['issues']


def test_inspect_windows_scheduler_tasks_detects_prefixed_entries(monkeypatch):
    monkeypatch.setattr(service, '_is_windows_host', lambda: True)

    class _Result:
        returncode = 0
        stdout = '"\\\\di-effect-autonomous-poll","Ready"\n"\\SomeOtherTask","Ready"\n'
        stderr = ''

    monkeypatch.setattr(service, 'run_command', lambda *args, **kwargs: _Result())  # noqa: ARG005
    snapshot = service._inspect_windows_scheduler_tasks()  # noqa: SLF001
    assert snapshot['supported'] is True
    assert snapshot['query_exit_code'] == 0
    assert any(item.endswith('di-effect-autonomous-poll') for item in snapshot['detected'])


def test_list_process_rows_uses_resolved_powershell(monkeypatch):
    captured = {}
    monkeypatch.setattr(service, '_is_windows_host', lambda: True)
    monkeypatch.setattr(service, '_resolve_windows_powershell', lambda: 'pwsh')  # noqa: SLF001

    def _fake_run_command(command, **_kwargs):  # noqa: ANN001
        captured['command'] = list(command)
        return SimpleNamespace(returncode=0, stdout='[]', stderr='')

    monkeypatch.setattr(service, 'run_command', _fake_run_command)

    assert service._list_process_rows() == []  # noqa: SLF001
    assert captured['command'][0] == 'pwsh'


def test_run_reap_orphans_flags_process_query_failure(monkeypatch):
    statuses = iter(
        [
            {
                'running': False,
                'healthy': False,
                'orphan_count': 0,
                'process_query_error': 'No PowerShell host found on PATH.',
            },
            {
                'running': False,
                'healthy': False,
                'orphan_count': 0,
                'process_query_error': 'No PowerShell host found on PATH.',
            },
        ]
    )
    monkeypatch.setattr(service, '_scheduler_status', lambda **_kwargs: next(statuses))  # noqa: SLF001
    monkeypatch.setattr(
        service,
        '_terminate_legacy_processes',
        lambda force: {'exit_code': 0, 'cleaned': force, 'targets': 0, 'pids': []},  # noqa: ARG005
    )
    monkeypatch.setattr(
        service,
        '_disable_windows_scheduler_tasks',
        lambda: {'exit_code': 0, 'records': [], 'detected': [], 'disabled': [], 'failed': []},
    )
    monkeypatch.setattr(
        service,
        '_remove_host_residue_files',
        lambda: {'exit_code': 0, 'removed': [], 'failed': []},
    )

    payload = service._run_reap_orphans(force=False, max_heartbeat_age_seconds=300)  # noqa: SLF001

    assert payload['exit_code'] == 1
    assert 'host_process_query_failed' in payload['issues']


def test_run_recover_fails_when_host_cleanup_fails(monkeypatch):
    monkeypatch.setattr(
        service,
        '_run_reap_orphans',
        lambda **_kwargs: {'exit_code': 1, 'issues': ['failed']},
    )
    recover = service._run_recover(  # noqa: SLF001
        args=_args(),
        require_running=True,
        require_healthy=True,
        require_orphan_free=True,
        require_startup=False,
        cleanup_mcp=False,
        force=True,
    )
    assert recover['exit_code'] == 1
    assert recover['issues'] == ['host_residue_cleanup_failed']


def test_run_temporal_action_propagates_schedule_policy_options(monkeypatch, tmp_path):
    monkeypatch.setattr(service, 'repo_root', lambda: tmp_path)
    captured = {}

    def _fake_temporal_run(args):  # noqa: ANN001
        captured['action'] = str(args.action)
        captured['overlap_policy'] = str(args.overlap_policy)
        captured['catchup_window_seconds'] = int(args.catchup_window_seconds)
        captured['cycle_executor_mode'] = str(args.cycle_executor_mode)
        report_path = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'temporal_schedules_report.json'
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps({'issues': []}, ensure_ascii=True), encoding='utf-8')
        return 0

    monkeypatch.setattr(service.manage_temporal_schedules, '_run', _fake_temporal_run)  # noqa: SLF001

    payload = service._run_temporal_action(  # noqa: SLF001
        action='apply',
        args=_args(
            overlap_policy='skip',
            catchup_window_seconds=321,
            cycle_executor_mode='scheduled',
            temporal_report_path='var/artifacts/autonomy/temporal_schedules_report.json',
        ),
    )
    assert payload['exit_code'] == 0
    assert captured['action'] == 'apply'
    assert captured['overlap_policy'] == 'skip'
    assert captured['catchup_window_seconds'] == 321
    assert captured['cycle_executor_mode'] == 'scheduled'
