"""Tests for Temporal worker execution helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_orchestration.workers.temporal.execution as execution

# ============================================================================
# Tests
# ============================================================================


def test_build_execution_record_preserves_temporal_context() -> None:
    record = execution.build_execution_record(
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
            'invocation_trigger': 'periodic',
            'invocation_reason': 'batched_signal_aggregation',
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
    assert record['invocation_trigger'] == 'periodic'
    assert record['invocation_reason'] == 'batched_signal_aggregation'
    assert record['elapsed_seconds'] == 3.142


def test_build_execution_report_collects_failed_rows() -> None:
    payload = execution.build_execution_report(
        generated_at='2026-04-11T00:00:00Z',
        profile='weekly',
        fail_fast=True,
        records=[
            {'status': 'success', 'label': 'ok'},
            {'status': 'failed', 'label': 'broken', 'reason': 'command_failed'},
        ],
        source='repo.temporal.cycle',
    )
    assert payload['status'] == 'failed'
    assert payload['judgment'] == 'failed'
    assert payload['reason'] == 'stage_failed'
    assert payload['ok'] is False
    assert payload['fail_fast'] is True
    assert payload['failed'] == [
        {'status': 'failed', 'label': 'broken', 'reason': 'command_failed'}
    ]
