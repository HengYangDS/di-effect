"""Tests for Temporal schedule payload helpers."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_orchestration.workers.temporal.scheduling.payloads.identity import ScheduleIdentity
from di_effect_orchestration.workers.temporal.scheduling.payloads.identity import ScheduleRoute
from di_effect_orchestration.workers.temporal.scheduling.payloads.plan import SchedulePayloadPlan
from di_effect_orchestration.workers.temporal.scheduling.payloads.rendering import (
    build_schedule_payload,
)
from di_effect_orchestration.workers.temporal.scheduling.payloads.timing import ScheduleCadence
from di_effect_orchestration.workers.temporal.scheduling.payloads.timing import ScheduleTimeouts

# ============================================================================
# Tests
# ============================================================================


def test_build_schedule_payload_excludes_dynamic_submission_time() -> None:
    plan = SchedulePayloadPlan(
        identity=ScheduleIdentity(
            job_name='learning-tune',
            schedule_id='sched-1',
            workflow_name='di-effect.learning-tune',
            workflow_id='wf-1',
        ),
        route=ScheduleRoute(
            namespace='di-effect',
            task_queue='di-effect-command',
            profile='weekly',
            cycle_stage='architect',
            verify_mode='full',
            cycle_executor_mode='scheduled',
        ),
        cadence=ScheduleCadence(every_minutes=10, overlap_policy='skip'),
        timeouts=ScheduleTimeouts(
            activity_timeout_seconds=1800,
            workflow_execution_timeout_seconds=2400,
            run_timeout_seconds=2400,
            task_timeout_seconds=120,
        ),
        command=['python', '-m', 'x'],
        job_metadata={'lane': 'learning'},
        trigger_policy={
            'primary_trigger': 'periodic',
            'periodic_role': 'batch',
            'supports_periodic_schedule': True,
            'periodic_justification': 'batched_signal_aggregation',
        },
        temporal_contract={'activity_name': 'di-effect.run_shell_command'},
        invocation_context=None,
    )
    payload = build_schedule_payload(plan=plan)
    assert payload['job_name'] == 'learning-tune'
    assert payload['source_status'] == 'scheduled_execution'
    assert payload['trigger_policy'] == {
        'primary_trigger': 'periodic',
        'periodic_role': 'batch',
        'supports_periodic_schedule': True,
        'periodic_justification': 'batched_signal_aggregation',
    }
    assert payload['activity_timeout_seconds'] == 1800
    assert payload['workflow_execution_timeout_seconds'] == 2400
    assert payload['run_timeout_seconds'] == 2400
    assert payload['task_timeout_seconds'] == 120
    assert payload['invocation_trigger'] == 'periodic'
    assert payload['invocation_reason'] == 'batched_signal_aggregation'
    assert 'submitted_at' not in payload
