"""Tests for scripts.maintenance.manage_temporal_runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import manage_temporal_runtime as module

# ============================================================================
# Tests
# ============================================================================


def test_resolve_required_services_includes_defaults() -> None:
    services = module._resolve_required_services(raw='temporal,custom')  # noqa: SLF001
    assert services[0] == 'temporal'
    assert 'custom' in services
    assert 'temporal-postgres' in services
    assert 'temporal-ui' in services
    assert 'temporal-worker' in services


def test_collect_status_aggregates_running_and_healthy(monkeypatch) -> None:
    monkeypatch.setattr(
        module,
        '_collect_service_status',
        lambda **kwargs: {  # noqa: ARG005
            'exists': True,
            'running': True,
            'healthy': True,
        },
    )
    status = module._collect_status(  # noqa: SLF001
        compose_file=Path('docker-compose.yml'),
        env_file=None,
        project_name='demo',
        required_services=[
            'temporal-postgres',
            'temporal',
            'temporal-ui',
            'temporal-worker',
        ],
        timeout_seconds=10,
    )
    assert status['all_required_running'] is True
    assert status['all_required_healthy'] is True
    assert status['non_running_required_services'] == []
    assert status['unhealthy_required_services'] == []


def test_probe_cluster_health_success(monkeypatch) -> None:
    monkeypatch.setattr(
        module,
        '_safe_run_command',
        lambda *args, **kwargs: {  # noqa: ARG005
            'returncode': 0,
            'stdout': 'temporal.api.workflowservice.v1.WorkflowService: SERVING\n',
            'stderr': '',
        },
    )
    payload = module._probe_cluster_health(  # noqa: SLF001
        compose_file=Path('docker-compose.yml'),
        env_file=None,
        project_name='demo',
        timeout_seconds=10,
    )
    assert payload['checked'] is True
    assert payload['healthy'] is True
    assert payload['not_applicable'] is False


def test_probe_cluster_health_cli_missing_is_not_applicable(monkeypatch) -> None:
    monkeypatch.setattr(
        module,
        '_safe_run_command',
        lambda *args, **kwargs: {  # noqa: ARG005
            'returncode': 127,
            'stdout': '',
            'stderr': 'tctl: not found',
        },
    )
    payload = module._probe_cluster_health(  # noqa: SLF001
        compose_file=Path('docker-compose.yml'),
        env_file=None,
        project_name='demo',
        timeout_seconds=10,
    )
    assert payload['checked'] is False
    assert payload['not_applicable'] is True
    assert payload['reason'] == 'tctl_unavailable'


def test_dispatch_start_fails_when_required_services_not_ready(monkeypatch, tmp_path: Path) -> None:
    compose_file = tmp_path / 'docker-compose.yml'
    compose_file.write_text('services: {}\n', encoding='utf-8')
    monkeypatch.setattr(module, '_docker_up', lambda **kwargs: {'exit_code': 0, 'issues': []})  # noqa: ARG005
    monkeypatch.setattr(module, '_wait_for_ready', lambda **kwargs: {'ready': False})  # noqa: ARG005
    payload = module._dispatch_action(  # noqa: SLF001
        root=tmp_path,
        action='start',
        compose_file=compose_file,
        env_file=None,
        project_name='demo',
        required_services=[
            'temporal-postgres',
            'temporal',
            'temporal-ui',
            'temporal-worker',
        ],
        timeout_seconds=5,
    )
    assert payload['exit_code'] == 1
    assert payload['issues'] == ['temporal_start_not_ready']


def test_run_returns_nonzero_when_doctor_report_unhealthy(monkeypatch, tmp_path: Path) -> None:
    compose_file = tmp_path / 'docker-compose.yml'
    compose_file.write_text('services: {}\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_probe_docker', lambda **kwargs: {'available': True})  # noqa: ARG005
    monkeypatch.setattr(
        module,
        '_dispatch_action',
        lambda **kwargs: {'exit_code': 0, 'issues': []},  # noqa: ARG005
    )
    monkeypatch.setattr(
        module,
        '_collect_status',
        lambda **kwargs: {  # noqa: ARG005
            'all_required_running': True,
            'all_required_healthy': False,
        },
    )
    monkeypatch.setattr(
        module,
        '_probe_cluster_health',
        lambda **kwargs: {  # noqa: ARG005
            'checked': True,
            'healthy': True,
            'not_applicable': False,
        },
    )
    monkeypatch.setattr(
        module,
        '_probe_task_queue_pollers',
        lambda **kwargs: {  # noqa: ARG005
            'checked': True,
            'healthy': True,
            'not_applicable': False,
            'workflow_poller_count': 1,
            'activity_poller_count': 1,
        },
    )
    args = SimpleNamespace(
        action='doctor',
        compose_file='docker-compose.yml',
        env_file='',
        project_name='demo',
        required_services='temporal-postgres,temporal,temporal-ui,temporal-worker',
        report_path='temporal-report.json',
        dispatch_report_path='temporal-dispatch.jsonl',
        max_dispatch_rows=50,
        docker_timeout_seconds=10,
        require_running=True,
        require_healthy=True,
        probe_cluster_health=True,
        probe_workflow_status=True,
    )
    code = module._run(args)  # noqa: SLF001
    assert code == 1


def test_collect_dispatch_summary_handles_missing_report(tmp_path: Path) -> None:
    summary = module._collect_dispatch_summary(  # noqa: SLF001
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        project_name='demo',
        timeout_seconds=10,
        dispatch_report_path=tmp_path / 'missing.jsonl',
        max_rows=20,
        max_age_hours=24,
    )
    assert summary['available'] is False
    assert int(summary['rows_analyzed']) == 0
    assert summary['workflow_status_counts'] == {}


def test_collect_dispatch_summary_counts_submission_and_status(monkeypatch, tmp_path: Path) -> None:
    report = tmp_path / 'dispatch.jsonl'
    report.write_text(
        '\n'.join(
            [
                '{"dispatch":{"submitted":true,"workflow_id":"wf-1"}}',
                '{"dispatch":{"submitted":false,"reason":"temporalio_unavailable"}}',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(
        module,
        '_probe_workflow_execution',
        lambda **kwargs: {  # noqa: ARG005
            'workflow_id': 'wf-1',
            'run_id': 'run-1',
            'status': 'Completed',
            'start_time': '',
            'close_time': '',
            'history_length': '11',
            'error': '',
        },
    )

    summary = module._collect_dispatch_summary(  # noqa: SLF001
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        project_name='demo',
        timeout_seconds=10,
        dispatch_report_path=report,
        max_rows=20,
        max_age_hours=24,
    )
    assert summary['available'] is True
    assert int(summary['rows_analyzed']) == 2
    assert int(summary['submitted_count']) == 1
    assert int(summary['submission_failure_count']) == 1
    assert summary['submission_failure_reasons'] == {'temporalio_unavailable': 1}
    assert summary['workflow_status_counts'] == {'Completed': 1}


def test_collect_dispatch_summary_filters_stale_rows(monkeypatch, tmp_path: Path) -> None:
    report = tmp_path / 'dispatch.jsonl'
    report.write_text(
        '\n'.join(
            [
                '{"started_at":"2000-01-01T00:00:00Z","dispatch":{"submitted":true,"workflow_id":"wf-old"}}',
                '{"started_at":"2099-01-01T00:00:00Z","dispatch":{"submitted":true,"workflow_id":"wf-new"}}',
            ]
        )
        + '\n',
        encoding='utf-8',
    )

    monkeypatch.setattr(
        module,
        '_probe_workflow_execution',
        lambda **kwargs: {  # noqa: ARG005
            'workflow_id': kwargs.get('workflow_id', ''),
            'run_id': 'run-1',
            'status': 'Completed',
            'start_time': '',
            'close_time': '',
            'history_length': '11',
            'error': '',
        },
    )

    summary = module._collect_dispatch_summary(  # noqa: SLF001
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        project_name='demo',
        timeout_seconds=10,
        dispatch_report_path=report,
        max_rows=20,
        max_age_hours=24,
    )
    assert int(summary['rows_filtered_by_age']) == 1
    assert int(summary['rows_analyzed']) == 1
    assert int(summary['submitted_count']) == 1


def test_run_doctor_fails_when_running_workflow_threshold_exceeded(
    monkeypatch, tmp_path: Path
) -> None:
    compose_file = tmp_path / 'docker-compose.yml'
    compose_file.write_text('services: {}\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_probe_docker', lambda **kwargs: {'available': True})  # noqa: ARG005
    monkeypatch.setattr(module, '_dispatch_action', lambda **kwargs: {'exit_code': 0, 'issues': []})  # noqa: ARG005
    monkeypatch.setattr(
        module,
        '_collect_status',
        lambda **kwargs: {  # noqa: ARG005
            'all_required_running': True,
            'all_required_healthy': True,
        },
    )
    monkeypatch.setattr(
        module,
        '_collect_dispatch_summary',
        lambda **kwargs: {  # noqa: ARG005
            'rows_analyzed': 4,
            'submitted_count': 4,
            'submission_failure_count': 0,
            'submission_failure_reasons': {},
            'workflow_status_counts': {'Running': 3},
        },
    )
    monkeypatch.setattr(
        module,
        '_probe_cluster_health',
        lambda **kwargs: {  # noqa: ARG005
            'checked': True,
            'healthy': True,
            'not_applicable': False,
        },
    )
    monkeypatch.setattr(
        module,
        '_probe_task_queue_pollers',
        lambda **kwargs: {  # noqa: ARG005
            'checked': True,
            'healthy': True,
            'not_applicable': False,
            'workflow_poller_count': 1,
            'activity_poller_count': 1,
        },
    )
    args = SimpleNamespace(
        action='doctor',
        compose_file='docker-compose.yml',
        env_file='',
        project_name='demo',
        required_services='temporal-postgres,temporal,temporal-ui,temporal-worker',
        report_path='temporal-report.json',
        dispatch_report_path='temporal-dispatch.jsonl',
        max_dispatch_rows=50,
        max_running_workflows=1,
        max_submission_failure_rate=0.5,
        docker_timeout_seconds=10,
        require_running=True,
        require_healthy=True,
        probe_cluster_health=True,
        probe_workflow_status=True,
    )
    code = module._run(args)  # noqa: SLF001
    assert code == 1


def test_run_doctor_fails_when_submission_failure_rate_exceeded(
    monkeypatch, tmp_path: Path
) -> None:
    compose_file = tmp_path / 'docker-compose.yml'
    compose_file.write_text('services: {}\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_probe_docker', lambda **kwargs: {'available': True})  # noqa: ARG005
    monkeypatch.setattr(module, '_dispatch_action', lambda **kwargs: {'exit_code': 0, 'issues': []})  # noqa: ARG005
    monkeypatch.setattr(
        module,
        '_collect_status',
        lambda **kwargs: {  # noqa: ARG005
            'all_required_running': True,
            'all_required_healthy': True,
        },
    )
    monkeypatch.setattr(
        module,
        '_collect_dispatch_summary',
        lambda **kwargs: {  # noqa: ARG005
            'rows_analyzed': 3,
            'submitted_count': 1,
            'submission_failure_count': 2,
            'submission_failure_reasons': {'temporal_submit_failed': 2},
            'workflow_status_counts': {'Completed': 1},
        },
    )
    monkeypatch.setattr(
        module,
        '_probe_cluster_health',
        lambda **kwargs: {  # noqa: ARG005
            'checked': True,
            'healthy': True,
            'not_applicable': False,
        },
    )
    monkeypatch.setattr(
        module,
        '_probe_task_queue_pollers',
        lambda **kwargs: {  # noqa: ARG005
            'checked': True,
            'healthy': True,
            'not_applicable': False,
            'workflow_poller_count': 1,
            'activity_poller_count': 1,
        },
    )
    args = SimpleNamespace(
        action='doctor',
        compose_file='docker-compose.yml',
        env_file='',
        project_name='demo',
        required_services='temporal-postgres,temporal,temporal-ui,temporal-worker',
        report_path='temporal-report.json',
        dispatch_report_path='temporal-dispatch.jsonl',
        max_dispatch_rows=50,
        max_running_workflows=10,
        max_submission_failure_rate=0.4,
        docker_timeout_seconds=10,
        require_running=True,
        require_healthy=True,
        probe_cluster_health=True,
        probe_workflow_status=True,
    )
    code = module._run(args)  # noqa: SLF001
    assert code == 1


def test_run_doctor_fails_when_timed_out_workflow_threshold_exceeded(
    monkeypatch, tmp_path: Path
) -> None:
    compose_file = tmp_path / 'docker-compose.yml'
    compose_file.write_text('services: {}\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_probe_docker', lambda **kwargs: {'available': True})  # noqa: ARG005
    monkeypatch.setattr(module, '_dispatch_action', lambda **kwargs: {'exit_code': 0, 'issues': []})  # noqa: ARG005
    monkeypatch.setattr(
        module,
        '_collect_status',
        lambda **kwargs: {  # noqa: ARG005
            'all_required_running': True,
            'all_required_healthy': True,
        },
    )
    monkeypatch.setattr(
        module,
        '_collect_dispatch_summary',
        lambda **kwargs: {  # noqa: ARG005
            'rows_analyzed': 4,
            'submitted_count': 4,
            'submission_failure_count': 0,
            'submission_failure_reasons': {},
            'workflow_status_counts': {'TimedOut': 2},
            'timed_out_count': 2,
        },
    )
    monkeypatch.setattr(
        module,
        '_probe_cluster_health',
        lambda **kwargs: {  # noqa: ARG005
            'checked': True,
            'healthy': True,
            'not_applicable': False,
        },
    )
    monkeypatch.setattr(
        module,
        '_probe_task_queue_pollers',
        lambda **kwargs: {  # noqa: ARG005
            'checked': True,
            'healthy': True,
            'not_applicable': False,
            'workflow_poller_count': 1,
            'activity_poller_count': 1,
        },
    )
    args = SimpleNamespace(
        action='doctor',
        compose_file='docker-compose.yml',
        env_file='',
        project_name='demo',
        required_services='temporal-postgres,temporal,temporal-ui,temporal-worker',
        report_path='temporal-report.json',
        dispatch_report_path='temporal-dispatch.jsonl',
        max_dispatch_rows=50,
        max_running_workflows=10,
        max_timed_out_workflows=1,
        max_submission_failure_rate=0.4,
        docker_timeout_seconds=10,
        require_running=True,
        require_healthy=True,
        probe_cluster_health=True,
        probe_workflow_status=True,
    )
    code = module._run(args)  # noqa: SLF001
    assert code == 1


def test_run_doctor_fails_when_task_queue_pollers_insufficient(monkeypatch, tmp_path: Path) -> None:
    compose_file = tmp_path / 'docker-compose.yml'
    compose_file.write_text('services: {}\n', encoding='utf-8')
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_probe_docker', lambda **kwargs: {'available': True})  # noqa: ARG005
    monkeypatch.setattr(module, '_dispatch_action', lambda **kwargs: {'exit_code': 0, 'issues': []})  # noqa: ARG005
    monkeypatch.setattr(
        module,
        '_collect_status',
        lambda **kwargs: {  # noqa: ARG005
            'all_required_running': True,
            'all_required_healthy': True,
        },
    )
    monkeypatch.setattr(
        module,
        '_collect_dispatch_summary',
        lambda **kwargs: {  # noqa: ARG005
            'rows_analyzed': 0,
            'submitted_count': 0,
            'submission_failure_count': 0,
            'submission_failure_reasons': {},
            'workflow_status_counts': {},
            'timed_out_count': 0,
        },
    )
    monkeypatch.setattr(
        module,
        '_probe_cluster_health',
        lambda **kwargs: {  # noqa: ARG005
            'checked': True,
            'healthy': True,
            'not_applicable': False,
        },
    )
    monkeypatch.setattr(
        module,
        '_probe_task_queue_pollers',
        lambda **kwargs: {  # noqa: ARG005
            'checked': True,
            'healthy': False,
            'not_applicable': False,
            'workflow_poller_count': 0,
            'activity_poller_count': 0,
        },
    )
    args = SimpleNamespace(
        action='doctor',
        compose_file='docker-compose.yml',
        env_file='',
        project_name='demo',
        required_services='temporal-postgres,temporal,temporal-ui,temporal-worker',
        report_path='temporal-report.json',
        dispatch_report_path='temporal-dispatch.jsonl',
        max_dispatch_rows=50,
        max_running_workflows=10,
        max_timed_out_workflows=1,
        max_submission_failure_rate=0.4,
        docker_timeout_seconds=10,
        require_running=True,
        require_healthy=True,
        probe_cluster_health=True,
        probe_workflow_status=True,
    )
    code = module._run(args)  # noqa: SLF001
    assert code == 1
