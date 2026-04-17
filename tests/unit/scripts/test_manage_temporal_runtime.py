"""Tests for scripts.maintenance.manage_temporal_runtime."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path
from types import SimpleNamespace

from scripts.maintenance import manage_temporal_runtime as module
from tests._json import write_jsonl_documents_file
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def _isolate_runtime_fact_resolution(monkeypatch, tmp_path: Path) -> None:
    """Keep runtime fact tests scoped to the synthetic tmp repo."""
    resolve_runtime_fact_rows = module.chronicle_runtime.resolve_runtime_fact_rows
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.chronicle_runtime,
        'resolve_runtime_fact_rows',
        lambda **kwargs: resolve_runtime_fact_rows(**kwargs, primary_root=tmp_path),
    )


def test_resolve_required_services_includes_defaults() -> None:
    services = module._resolve_required_services(raw='temporal,custom')  # noqa: SLF001
    assert services[0] == 'temporal'
    assert 'custom' in services
    assert 'temporal-postgres' in services
    assert 'temporal-ui' in services
    assert 'temporal-worker' in services


def test_env_default_value_prefers_temporal_address_contract(monkeypatch) -> None:
    monkeypatch.delenv('TEMPORAL_ADDRESS', raising=False)
    monkeypatch.delenv('TEMPORAL_WORKER_ADDRESS', raising=False)
    value = module._env_default_value(  # noqa: SLF001
        'TEMPORAL_ADDRESS',
        'TEMPORAL_WORKER_ADDRESS',
        repo_env={
            'TEMPORAL_ADDRESS': 'temporal.gateway:8233',
            'TEMPORAL_WORKER_ADDRESS': 'temporal.internal:7233',
        },
    )
    assert value == 'temporal.gateway:8233'


def test_env_default_value_falls_back_to_worker_address_contract(monkeypatch) -> None:
    monkeypatch.delenv('TEMPORAL_ADDRESS', raising=False)
    monkeypatch.delenv('TEMPORAL_WORKER_ADDRESS', raising=False)
    value = module._env_default_value(  # noqa: SLF001
        'TEMPORAL_ADDRESS',
        'TEMPORAL_WORKER_ADDRESS',
        repo_env={'TEMPORAL_WORKER_ADDRESS': 'temporal.internal:7233'},
    )
    assert value == 'temporal.internal:7233'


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
        temporal_address='temporal:7233',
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
        temporal_address='temporal:7233',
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
        temporal_address='temporal:7233',
        temporal_namespace='di-effect',
        temporal_namespace_retention='168h',
        temporal_namespace_description='di-effect autonomous runtime namespace',
        temporal_namespace_owner_email='platform@di-effect.local',
        temporal_namespace_data='managed_by:di-effect,runtime:autonomy,scope:service',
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
        runtime_fact_path='temporal-runtime-facts.jsonl',
        max_runtime_fact_rows=50,
        docker_timeout_seconds=10,
        require_running=True,
        require_healthy=True,
        probe_cluster_health=True,
        probe_workflow_status=True,
    )
    code = module._run(args)  # noqa: SLF001
    assert code == 1


def test_collect_runtime_fact_summary_handles_missing_report(monkeypatch, tmp_path: Path) -> None:
    _isolate_runtime_fact_resolution(monkeypatch, tmp_path)
    summary = module._collect_runtime_fact_summary(  # noqa: SLF001
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        project_name='demo',
        timeout_seconds=10,
        runtime_fact_path=tmp_path / 'missing.jsonl',
        max_rows=20,
        max_age_hours=24,
        temporal_address='temporal:7233',
        temporal_namespace='di-effect',
    )
    assert summary['available'] is False
    assert int(summary['rows_analyzed']) == 0
    assert summary['workflow_status_counts'] == {}


def test_collect_runtime_fact_summary_counts_submission_and_status(
    monkeypatch, tmp_path: Path
) -> None:
    _isolate_runtime_fact_resolution(monkeypatch, tmp_path)
    report = tmp_path / 'runtime_facts.jsonl'
    report.write_text(
        '\n'.join(
            [
                '{"runtime_fact_submitted":true,"workflow_id":"wf-1"}',
                '{"runtime_fact_submitted":false,"runtime_fact_reason":"temporalio_unavailable"}',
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

    summary = module._collect_runtime_fact_summary(  # noqa: SLF001
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        project_name='demo',
        timeout_seconds=10,
        runtime_fact_path=report,
        max_rows=20,
        max_age_hours=24,
        temporal_address='temporal:7233',
        temporal_namespace='di-effect',
    )
    assert summary['available'] is True
    assert int(summary['rows_analyzed']) == 2
    assert int(summary['submitted_count']) == 1
    assert int(summary['submission_failure_count']) == 1
    assert summary['submission_failure_reasons'] == {'temporalio_unavailable': 1}
    assert summary['workflow_status_counts'] == {'Completed': 1}
    assert summary['runtime_fact_source'] == 'runtime_fact'


def test_collect_runtime_fact_summary_filters_stale_rows(monkeypatch, tmp_path: Path) -> None:
    _isolate_runtime_fact_resolution(monkeypatch, tmp_path)
    report = tmp_path / 'runtime_facts.jsonl'
    report.write_text(
        '\n'.join(
            [
                '{"started_at":"2000-01-01T00:00:00Z","runtime_fact_submitted":true,"workflow_id":"wf-old"}',
                '{"started_at":"2099-01-01T00:00:00Z","runtime_fact_submitted":true,"workflow_id":"wf-new"}',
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

    summary = module._collect_runtime_fact_summary(  # noqa: SLF001
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        project_name='demo',
        timeout_seconds=10,
        runtime_fact_path=report,
        max_rows=20,
        max_age_hours=24,
        temporal_address='temporal:7233',
        temporal_namespace='di-effect',
    )
    assert int(summary['rows_filtered_by_age']) == 1
    assert int(summary['rows_analyzed']) == 1
    assert int(summary['submitted_count']) == 1


def test_collect_runtime_fact_summary_accepts_top_level_schedule_payload_shape(
    monkeypatch, tmp_path: Path
) -> None:
    _isolate_runtime_fact_resolution(monkeypatch, tmp_path)
    report = tmp_path / 'runtime_facts.jsonl'
    report.write_text(
        '\n'.join(
            [
                '{"job_name":"learning_tune","workflow_id":"wf-1","source_status":"scheduled_execution","submitted_at":"2099-01-01T00:00:00Z"}'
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

    summary = module._collect_runtime_fact_summary(  # noqa: SLF001
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        project_name='demo',
        timeout_seconds=10,
        runtime_fact_path=report,
        max_rows=20,
        max_age_hours=24,
        temporal_address='temporal:7233',
        temporal_namespace='di-effect',
    )
    assert int(summary['submitted_count']) == 1
    assert summary['workflow_status_counts'] == {'Completed': 1}
    assert summary['workflow_status_counts_by_job'] == {'learning-tune': {'Completed': 1}}


def test_collect_runtime_fact_summary_does_not_treat_static_schedule_payload_as_submitted(
    monkeypatch, tmp_path: Path
) -> None:
    _isolate_runtime_fact_resolution(monkeypatch, tmp_path)
    report = tmp_path / 'runtime_facts.jsonl'
    report.write_text(
        '\n'.join(
            [
                '{"job_name":"learning_tune","workflow_id":"wf-1","source_status":"scheduled_execution"}'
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

    summary = module._collect_runtime_fact_summary(  # noqa: SLF001
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        project_name='demo',
        timeout_seconds=10,
        runtime_fact_path=report,
        max_rows=20,
        max_age_hours=24,
        temporal_address='temporal:7233',
        temporal_namespace='di-effect',
    )
    assert int(summary['submitted_count']) == 0
    assert int(summary['submission_failure_count']) == 1
    assert summary['workflow_status_counts'] == {}


def test_collect_runtime_fact_summary_prefers_temporal_chronicle(
    monkeypatch,
    tmp_path: Path,
) -> None:
    chronicle_path = tmp_path / 'var' / 'system' / 'chronicle.jsonl'
    runtime_fact_path = tmp_path / 'runtime_facts.jsonl'
    _isolate_runtime_fact_resolution(monkeypatch, tmp_path)
    write_jsonl_documents_file(
        chronicle_path,
        [
            {
                'type': 'kernel.chronicle',
                'entry_kind': 'run',
                'runtime': 'temporal',
                'job_name': 'learning-tune',
                'workflow_id': 'wf-1',
                'runtime_fact_submitted': True,
                'runtime_fact_submitted_at': '2099-01-01T00:00:00Z',
            }
        ],
        ensure_parent=True,
    )
    runtime_fact_path.write_text(
        '{"runtime_fact_submitted":false,"runtime_fact_reason":"legacy_should_not_win"}\n',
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

    summary = module._collect_runtime_fact_summary(  # noqa: SLF001
        compose_file=tmp_path / 'docker-compose.yml',
        env_file=None,
        project_name='demo',
        timeout_seconds=10,
        runtime_fact_path=runtime_fact_path,
        max_rows=20,
        max_age_hours=24,
        temporal_address='temporal:7233',
        temporal_namespace='di-effect',
    )

    assert summary['available'] is True
    assert summary['runtime_fact_source'] == 'chronicle'
    assert summary['runtime_fact_path'] == str(chronicle_path)
    assert summary['fallback_used'] is False
    assert int(summary['submitted_count']) == 1
    assert int(summary['submission_failure_count']) == 0
    assert summary['workflow_status_counts'] == {'Completed': 1}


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
        '_collect_runtime_fact_summary',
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
        runtime_fact_path='temporal-runtime-facts.jsonl',
        max_runtime_fact_rows=50,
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
        '_collect_runtime_fact_summary',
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
        runtime_fact_path='temporal-runtime-facts.jsonl',
        max_runtime_fact_rows=50,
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
        '_collect_runtime_fact_summary',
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
        runtime_fact_path='temporal-runtime-facts.jsonl',
        max_runtime_fact_rows=50,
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
        '_collect_runtime_fact_summary',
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
        runtime_fact_path='temporal-runtime-facts.jsonl',
        max_runtime_fact_rows=50,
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


def test_namespace_metadata_args_builds_expected_flags() -> None:
    args = module._namespace_metadata_args(  # noqa: SLF001
        retention='168h',
        description='demo namespace',
        owner_email='owner@example.com',
        namespace_data='managed_by:demo,runtime:test',
    )
    assert args == [
        '--description',
        'demo namespace',
        '--owner_email',
        'owner@example.com',
        '--retention',
        '168h',
        '--namespace_data',
        'managed_by:demo,runtime:test',
    ]


def test_looks_like_namespace_not_found() -> None:
    assert module._looks_like_namespace_not_found('Namespace does not exist')  # noqa: SLF001
    assert not module._looks_like_namespace_not_found('permission denied')  # noqa: SLF001


def test_ensure_temporal_namespace_reports_missing_without_create(monkeypatch) -> None:
    monkeypatch.setattr(
        module,
        '_safe_run_command',
        lambda *_args, **_kwargs: {
            'returncode': 1,
            'stdout': '',
            'stderr': 'Namespace does not exist.',
        },
    )
    payload = module._ensure_temporal_namespace(  # noqa: SLF001
        compose_file=Path('docker-compose.yml'),
        env_file=None,
        project_name='demo',
        timeout_seconds=10,
        temporal_address='temporal:7233',
        temporal_namespace='di-effect',
        retention='168h',
        description='desc',
        owner_email='owner@example.com',
        namespace_data='managed_by:demo',
        create_if_missing=False,
    )
    assert payload['exit_code'] == 1
    assert payload['reason'] == 'namespace_missing'


def test_ensure_temporal_namespace_updates_existing_namespace(monkeypatch) -> None:
    def _fake_safe_run_command(command, **_kwargs):  # noqa: ANN001
        joined = ' '.join(str(part) for part in command)
        if 'namespace describe' in joined:
            return {'returncode': 0, 'stdout': 'ok', 'stderr': ''}
        if 'namespace update' in joined:
            return {'returncode': 0, 'stdout': 'updated', 'stderr': ''}
        return {'returncode': 1, 'stdout': '', 'stderr': 'unexpected'}

    monkeypatch.setattr(module, '_safe_run_command', _fake_safe_run_command)
    payload = module._ensure_temporal_namespace(  # noqa: SLF001
        compose_file=Path('docker-compose.yml'),
        env_file=None,
        project_name='demo',
        timeout_seconds=10,
        temporal_address='temporal:7233',
        temporal_namespace='di-effect',
        retention='168h',
        description='desc',
        owner_email='owner@example.com',
        namespace_data='managed_by:demo',
        create_if_missing=True,
    )
    assert payload['exit_code'] == 0
    assert payload['created'] is False
    assert payload['updated'] is True


def test_evaluate_namespace_policy_detects_violation() -> None:
    payload = module.temporal_governance.evaluate_namespace_policy(
        temporal_namespace='default',
        allow_noncanonical=False,
    )
    assert payload['violated'] is True
    assert payload['canonical_namespace'] == 'di-effect'


def test_parse_open_workflow_ids_json() -> None:
    workflow_ids = module.temporal_governance.parse_open_workflow_ids_json(
        '[{"execution":{"workflowId":"wf-1"}},{"execution":{"workflowId":"wf-2"}}]'
    )
    assert workflow_ids == ['wf-1', 'wf-2']


def test_probe_default_namespace_isolation_not_healthy_when_default_active(monkeypatch) -> None:
    responses = [
        {'returncode': 0, 'stdout': 'di-effect-autonomy-single-agent-cycle\n', 'stderr': ''},
        {
            'returncode': 0,
            'stdout': '[{"execution":{"workflowId":"wf-default-1"}}]',
            'stderr': '',
        },
    ]

    def _fake_safe_run_command(*_args, **_kwargs):  # noqa: ANN001
        return responses.pop(0)

    monkeypatch.setattr(module, '_safe_run_command', _fake_safe_run_command)
    payload = module._probe_default_namespace_isolation(  # noqa: SLF001
        compose_file=Path('docker-compose.yml'),
        env_file=None,
        project_name='demo',
        timeout_seconds=10,
        temporal_address='temporal:7233',
    )
    assert payload['checked'] is True
    assert payload['healthy'] is False
    assert payload['schedule_count'] == 1
    assert payload['open_workflow_count'] == 1


def test_module_defaults_can_load_runtime_env_contract(monkeypatch) -> None:
    monkeypatch.setenv('TEMPORAL_ADDRESS', 'temporal.gateway:8233')
    monkeypatch.setenv('TEMPORAL_NAMESPACE', 'di-effect-dev')
    monkeypatch.setenv('TEMPORAL_TASK_QUEUE', 'di-effect-custom')
    monkeypatch.setenv('TEMPORAL_NAMESPACE_RETENTION', '240h')
    monkeypatch.setenv('TEMPORAL_NAMESPACE_DESCRIPTION', 'custom namespace')
    monkeypatch.setenv('TEMPORAL_NAMESPACE_OWNER_EMAIL', 'owner@example.com')
    monkeypatch.setenv('TEMPORAL_NAMESPACE_DATA', 'managed_by:test,runtime:temporal')
    reloaded = importlib.reload(module)
    try:
        assert reloaded._DEFAULTS.temporal_address == 'temporal.gateway:8233'  # noqa: SLF001
        assert reloaded._DEFAULTS.temporal_namespace == 'di-effect-dev'  # noqa: SLF001
        assert reloaded._DEFAULTS.temporal_task_queue == 'di-effect-custom'  # noqa: SLF001
        assert reloaded._DEFAULTS.temporal_namespace_retention == '240h'  # noqa: SLF001
        assert reloaded._DEFAULTS.temporal_namespace_description == 'custom namespace'  # noqa: SLF001
        assert reloaded._DEFAULTS.temporal_namespace_owner_email == 'owner@example.com'  # noqa: SLF001
        assert reloaded._DEFAULTS.temporal_namespace_data == 'managed_by:test,runtime:temporal'  # noqa: SLF001
    finally:
        monkeypatch.delenv('TEMPORAL_ADDRESS', raising=False)
        monkeypatch.delenv('TEMPORAL_NAMESPACE', raising=False)
        monkeypatch.delenv('TEMPORAL_TASK_QUEUE', raising=False)
        monkeypatch.delenv('TEMPORAL_NAMESPACE_RETENTION', raising=False)
        monkeypatch.delenv('TEMPORAL_NAMESPACE_DESCRIPTION', raising=False)
        monkeypatch.delenv('TEMPORAL_NAMESPACE_OWNER_EMAIL', raising=False)
        monkeypatch.delenv('TEMPORAL_NAMESPACE_DATA', raising=False)
        importlib.reload(reloaded)


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    profile_path = tmp_path / 'manage_temporal_runtime.toml'
    write_toml_mapping_text_file(
        profile_path,
        '\n'.join(
            [
                '[defaults]',
                'action = "doctor"',
                'compose_file = ""',
                'env_file = ""',
                'project_name = ""',
                'required_services = ""',
                'report_path = ""',
                'runtime_fact_path = ""',
                'max_runtime_fact_rows = 75',
                'max_runtime_fact_age_hours = 12',
                'max_running_workflows = 8',
                'max_timed_out_workflows = 2',
                'max_submission_failure_rate = 0.5',
                'temporal_address = "temporal:8233"',
                'temporal_namespace = ""',
                'temporal_task_queue = "di-effect-custom"',
                'temporal_namespace_retention = "240h"',
                'temporal_namespace_description = "custom namespace"',
                'temporal_namespace_owner_email = "owner@example.com"',
                'temporal_namespace_data = "managed_by:test,runtime:temporal"',
                'probe_task_queue_pollers = false',
                'min_workflow_pollers = 2',
                'min_activity_pollers = 3',
                'allow_noncanonical_namespace = true',
                'probe_default_namespace = false',
                'docker_timeout_seconds = 45',
                'require_running = false',
                'require_healthy = false',
                'probe_cluster_health = false',
                'probe_workflow_status = false',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('TEMPORAL_ADDRESS', 'temporal.gateway:7233')
    monkeypatch.setenv('TEMPORAL_NAMESPACE', 'di-effect-env')
    monkeypatch.setenv('TEMPORAL_TASK_QUEUE', 'di-effect-env-queue')
    monkeypatch.setenv('TEMPORAL_NAMESPACE_RETENTION', '336h')
    monkeypatch.setenv('TEMPORAL_NAMESPACE_DESCRIPTION', 'env namespace')
    monkeypatch.setenv('TEMPORAL_NAMESPACE_OWNER_EMAIL', 'env@example.com')
    monkeypatch.setenv('TEMPORAL_NAMESPACE_DATA', 'managed_by:env')
    monkeypatch.setenv('DI_EFFECT_MANAGE_TEMPORAL_RUNTIME_PROFILE_PATH', str(profile_path))
    reloaded = importlib.reload(module)
    try:
        assert reloaded._DEFAULTS.action == 'doctor'  # noqa: SLF001
        assert reloaded._DEFAULTS.compose_file == reloaded.TEMPORAL_COMPOSE_REL  # noqa: SLF001
        assert reloaded._DEFAULTS.env_file == reloaded.TOOLS_ENV_LOCAL_REL  # noqa: SLF001
        assert reloaded._DEFAULTS.project_name == reloaded.TEMPORAL_COMPOSE_PROJECT_NAME  # noqa: SLF001
        assert reloaded._DEFAULTS.required_services == ','.join(reloaded.TEMPORAL_REQUIRED_SERVICES)  # noqa: SLF001
        assert reloaded._DEFAULTS.report_path == reloaded.AUTONOMY_TEMPORAL_RUNTIME_REPORT_JSON  # noqa: SLF001
        assert (
            reloaded._DEFAULTS.runtime_fact_path == reloaded.AUTONOMY_TEMPORAL_RUNTIME_FACTS_JSONL
        )  # noqa: SLF001
        assert reloaded._DEFAULTS.max_runtime_fact_rows == 75  # noqa: SLF001
        assert reloaded._DEFAULTS.max_runtime_fact_age_hours == 12  # noqa: SLF001
        assert reloaded._DEFAULTS.max_running_workflows == 8  # noqa: SLF001
        assert reloaded._DEFAULTS.max_timed_out_workflows == 2  # noqa: SLF001
        assert reloaded._DEFAULTS.max_submission_failure_rate == 0.5  # noqa: SLF001
        assert reloaded._DEFAULTS.temporal_address == 'temporal:8233'  # noqa: SLF001
        assert (
            reloaded._DEFAULTS.temporal_namespace
            == reloaded.temporal_governance.CANONICAL_NAMESPACE
        )
        assert reloaded._DEFAULTS.temporal_task_queue == 'di-effect-custom'  # noqa: SLF001
        assert reloaded._DEFAULTS.temporal_namespace_retention == '240h'  # noqa: SLF001
        assert reloaded._DEFAULTS.temporal_namespace_description == 'custom namespace'  # noqa: SLF001
        assert reloaded._DEFAULTS.temporal_namespace_owner_email == 'owner@example.com'  # noqa: SLF001
        assert reloaded._DEFAULTS.temporal_namespace_data == 'managed_by:test,runtime:temporal'  # noqa: SLF001
        assert reloaded._DEFAULTS.probe_task_queue_pollers is False  # noqa: SLF001
        assert reloaded._DEFAULTS.min_workflow_pollers == 2  # noqa: SLF001
        assert reloaded._DEFAULTS.min_activity_pollers == 3  # noqa: SLF001
        assert reloaded._DEFAULTS.allow_noncanonical_namespace is True  # noqa: SLF001
        assert reloaded._DEFAULTS.probe_default_namespace is False  # noqa: SLF001
        assert reloaded._DEFAULTS.docker_timeout_seconds == 45  # noqa: SLF001
        assert reloaded._DEFAULTS.require_running is False  # noqa: SLF001
        assert reloaded._DEFAULTS.require_healthy is False  # noqa: SLF001
        assert reloaded._DEFAULTS.probe_cluster_health is False  # noqa: SLF001
        assert reloaded._DEFAULTS.probe_workflow_status is False  # noqa: SLF001
    finally:
        monkeypatch.delenv('TEMPORAL_ADDRESS', raising=False)
        monkeypatch.delenv('TEMPORAL_NAMESPACE', raising=False)
        monkeypatch.delenv('TEMPORAL_TASK_QUEUE', raising=False)
        monkeypatch.delenv('TEMPORAL_NAMESPACE_RETENTION', raising=False)
        monkeypatch.delenv('TEMPORAL_NAMESPACE_DESCRIPTION', raising=False)
        monkeypatch.delenv('TEMPORAL_NAMESPACE_OWNER_EMAIL', raising=False)
        monkeypatch.delenv('TEMPORAL_NAMESPACE_DATA', raising=False)
        monkeypatch.delenv('DI_EFFECT_MANAGE_TEMPORAL_RUNTIME_PROFILE_PATH', raising=False)
        importlib.reload(reloaded)
