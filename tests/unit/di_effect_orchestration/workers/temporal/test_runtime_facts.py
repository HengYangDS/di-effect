"""Tests for Temporal runtime-fact helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_orchestration.workers.temporal.runtime_facts as runtime_facts

# ============================================================================
# Tests
# ============================================================================


def test_normalize_runtime_fact_row_accepts_top_level_schedule_payload() -> None:
    row = runtime_facts.normalize_runtime_fact_row(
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
    assert row['invocation_trigger'] == 'periodic'
    assert row['invocation_reason'] == 'scheduled_execution'


def test_normalize_runtime_fact_row_accepts_temporal_chronicle_execution() -> None:
    row = runtime_facts.normalize_runtime_fact_row(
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
                'invocation_trigger': 'periodic',
                'invocation_reason': 'event_gap_reconcile',
                'runtime_fact': {
                    'submitted': True,
                    'submitted_at': '2026-04-11T00:00:00Z',
                    'workflow_status': 'Running',
                    'invocation_trigger': 'periodic',
                    'invocation_reason': 'event_gap_reconcile',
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
    assert row['invocation_trigger'] == 'periodic'
    assert row['invocation_reason'] == 'event_gap_reconcile'


def test_runtime_fact_row_timestamp_accepts_temporal_chronicle_execution() -> None:
    timestamp = runtime_facts.runtime_fact_row_timestamp(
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


def test_build_runtime_fact_record_uses_execution_started_at_as_submission_time() -> None:
    row = runtime_facts.build_runtime_fact_record(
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
            'invocation_trigger': 'periodic',
            'invocation_reason': 'batched_signal_aggregation',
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
    assert row['invocation_trigger'] == 'periodic'
    assert row['invocation_reason'] == 'batched_signal_aggregation'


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
    rows = runtime_facts.load_runtime_fact_rows(
        path=path,
        max_rows=20,
        read_lines_fn=lambda file_path, encoding='utf-8': file_path.read_text(  # noqa: ARG005
            encoding=encoding
        ).splitlines(),
    )
    assert rows == [{'runtime_fact_submitted': True, 'workflow_id': 'wf-1'}]
