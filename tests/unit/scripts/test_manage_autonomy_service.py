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
