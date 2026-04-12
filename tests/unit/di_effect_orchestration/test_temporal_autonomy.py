"""Tests for di_effect_orchestration.temporal_autonomy."""

from datetime import timedelta
from pathlib import Path

import di_effect_orchestration.temporal_autonomy as domain


def test_contracts_normalize_job_name_alias() -> None:
    assert domain.normalize_job_name('learning_tune') == 'learning-tune'
    assert domain.normalize_job_name('single-agent-cycle') == 'single-agent-cycle'


def test_contracts_resolve_schedule_workflow_name_template() -> None:
    resolved = domain.resolve_schedule_workflow_name(
        template='di-effect.{job_name}',
        job_name='opportunity_discovery',
    )
    assert resolved == 'di-effect.opportunity-discovery'


def test_schedules_resolve_job_temporal_contract_defaults() -> None:
    contract = domain.resolve_job_temporal_contract(
        job_name='learning-ingest',
        execution_timeout_seconds=3600,
    )
    assert int(contract['run_timeout_seconds']) >= 3600
    assert int(contract['task_timeout_seconds']) > 0
    retry = dict(contract.get('retry') or {})
    assert int(retry.get('maximum_attempts', 0)) >= 1


def test_schedules_build_retry_policy_uses_class() -> None:
    captured = {}

    class _RetryPolicy:
        def __init__(self, **kwargs):  # noqa: ANN003
            captured.update(kwargs)

    policy = domain.build_retry_policy(
        temporal_contract={
            'retry': {
                'initial_interval_seconds': 5,
                'backoff_coefficient': 2.0,
                'maximum_interval_seconds': 30,
                'maximum_attempts': 2,
                'non_retryable_error_types': ['X'],
            }
        },
        retry_policy_cls=_RetryPolicy,
        timedelta_factory=timedelta,
    )
    assert policy is not None
    assert captured['initial_interval'] == timedelta(seconds=5)
    assert captured['maximum_interval'] == timedelta(seconds=30)
    assert int(captured['maximum_attempts']) == 2


def test_worker_build_retryable_failure_exception() -> None:
    exc = domain.build_retryable_failure_exception(
        result={'status': 'failed', 'reason': 'command_timed_out'},
        application_error_cls=None,
    )
    assert isinstance(exc, RuntimeError)
    assert 'retryable workflow failure' in str(exc)


def test_build_execution_record_preserves_temporal_context() -> None:
    record = domain.build_execution_record(
        command=['python', '-m', 'demo'],
        exit_code=0,
        started_at='2026-04-11T00:00:00Z',
        finished_at='2026-04-11T00:00:03Z',
        stdout='ok',
        stderr='',
        timed_out=False,
        elapsed_seconds=3.14159,
        timeout_seconds=60,
        context={
            'source': 'temporal.worker',
            'stage': 'submit',
            'label': 'demo-step',
            'job_name': 'learning_tune',
            'workflow_id': 'wf-1',
            'workflow_name': 'di-effect.learning-tune',
            'schedule_id': 'sched-1',
        },
    )
    assert record['status'] == 'success'
    assert record['judgment'] == 'success'
    assert record['reason'] == ''
    assert record['job_name'] == 'learning-tune'
    assert record['source_job_name'] == 'learning-tune'
    assert record['workflow_id'] == 'wf-1'
    assert record['workflow_name'] == 'di-effect.learning-tune'
    assert record['schedule_id'] == 'sched-1'
    assert record['elapsed_seconds'] == 3.142


def test_build_execution_report_collects_failed_rows() -> None:
    payload = domain.build_execution_report(
        generated_at='2026-04-11T00:00:00Z',
        profile='weekly',
        fail_fast=True,
        records=[
            {'status': 'success', 'label': 'ok'},
            {'status': 'failed', 'label': 'broken', 'reason': 'command_failed'},
        ],
        source='scripts.maintenance.run_temporal_governance_cycle',
    )
    assert payload['status'] == 'failed'
    assert payload['judgment'] == 'failed'
    assert payload['reason'] == 'stage_failed'
    assert payload['ok'] is False
    assert payload['fail_fast'] is True
<<<<<<< HEAD
    assert payload['failed'] == [{'status': 'failed', 'label': 'broken', 'reason': 'command_failed'}]
||||||| cdf0a5b61
=======
    assert payload['failed'] == [
        {'status': 'failed', 'label': 'broken', 'reason': 'command_failed'}
    ]
>>>>>>> dev


def test_normalize_runtime_fact_row_accepts_top_level_schedule_payload() -> None:
    row = domain.normalize_runtime_fact_row(
        {
            'job_name': 'learning_tune',
            'workflow_id': 'wf-1',
            'workflow_status': 'Running',
            'source_status': 'scheduled_execution',
            'submitted_at': '2026-04-11T00:00:00Z',
        }
    )
    assert row['submitted'] is True
    assert row['job_name'] == 'learning-tune'
    assert row['source_job_name'] == 'learning-tune'
    assert row['workflow_id'] == 'wf-1'
    assert row['workflow_status'] == 'Running'


def test_normalize_runtime_fact_row_accepts_temporal_chronicle_execution() -> None:
    row = domain.normalize_runtime_fact_row(
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'run',
            'runtime': 'temporal',
            'job_name': 'learning-tune',
            'workflow_id': 'wf-1',
            'runtime_fact_submitted': True,
            'runtime_fact_submitted_at': '2026-04-11T00:00:00Z',
            'workflow_status': 'Running',
            'source_status': 'scheduled_execution',
            'payload': {
                'runtime': 'temporal',
                'runtime_fact': {
                    'submitted': True,
                    'submitted_at': '2026-04-11T00:00:00Z',
                    'workflow_status': 'Running',
                },
            },
        }
    )
    assert row['submitted'] is True
    assert row['job_name'] == 'learning-tune'
    assert row['source_job_name'] == 'learning-tune'
    assert row['workflow_id'] == 'wf-1'
    assert row['workflow_status'] == 'Running'
    assert row['submitted_at'] == '2026-04-11T00:00:00Z'


def test_runtime_fact_row_timestamp_accepts_temporal_chronicle_execution() -> None:
    timestamp = domain.runtime_fact_row_timestamp(
        {
            'type': 'kernel.chronicle',
            'entry_kind': 'run',
            'runtime': 'temporal',
            'recorded_at_utc': '2026-04-11T00:00:00Z',
            'workflow_id': 'wf-1',
            'runtime_fact_submitted': True,
            'runtime_fact_submitted_at': '2026-04-11T00:00:00Z',
        }
    )

    assert timestamp is not None
    assert timestamp.isoformat() == '2026-04-11T00:00:00+00:00'


def test_build_schedule_payload_excludes_dynamic_submission_time() -> None:
    payload = domain.build_schedule_payload(
        job_name='learning_tune',
        schedule_id='sched-1',
        workflow_name='di-effect.learning-tune',
        workflow_id='wf-1',
        namespace='di-effect',
        task_queue='di-effect-command',
        every_minutes=10,
        profile='weekly',
        cycle_stage='architect',
        verify_mode='full',
        cycle_executor_mode='scheduled',
        metadata={'lane': 'learning'},
        command=['python', '-m', 'x'],
        execution_timeout_seconds=1800,
        temporal_contract={'activity_name': 'di-effect.run_shell_command'},
    )
    assert payload['job_name'] == 'learning-tune'
    assert payload['source_status'] == 'scheduled_execution'
    assert 'submitted_at' not in payload


def test_build_runtime_fact_record_uses_execution_started_at_as_submission_time() -> None:
    row = domain.build_runtime_fact_record(
        payload={
            'job_name': 'learning_tune',
            'schedule_id': 'sched-1',
            'workflow_name': 'di-effect.learning-tune',
            'workflow_id': 'wf-1',
            'namespace': 'di-effect',
            'task_queue': 'di-effect-command',
            'profile': 'weekly',
            'cycle_stage': 'architect',
            'verify_mode': 'full',
            'cycle_executor_mode': 'scheduled',
            'source_status': 'scheduled_execution',
        },
        result={
            'status': 'success',
            'reason': '',
            'started_at': '2026-04-11T00:00:00Z',
            'finished_at': '2026-04-11T00:00:03Z',
            'exit_code': 0,
        },
        run_id='run-1',
    )
    assert row['source_job_name'] == 'learning-tune'
    assert row['runtime_fact_submitted'] is True
    assert row['workflow_id'] == 'wf-1'
    assert row['run_id'] == 'run-1'
    assert row['runtime_fact_submitted_at'] == '2026-04-11T00:00:00Z'


def test_load_runtime_fact_rows_ignores_invalid_lines(tmp_path: Path) -> None:
    path = tmp_path / 'runtime_facts.jsonl'
    path.write_text(
        '\n'.join(
            [
                '{"runtime_fact_submitted":true,"workflow_id":"wf-1"}',
                'not-json',
                '',
            ]
        )
        + '\n',
        encoding='utf-8',
    )
    rows = domain.load_runtime_fact_rows(
        path=path,
        max_rows=20,
        read_lines_fn=lambda file_path, encoding='utf-8': file_path.read_text(  # noqa: ARG005
            encoding=encoding
        ).splitlines(),
    )
    assert rows == [{'runtime_fact_submitted': True, 'workflow_id': 'wf-1'}]
