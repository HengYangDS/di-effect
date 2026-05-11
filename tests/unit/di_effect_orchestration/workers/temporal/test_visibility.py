"""Tests for Temporal managed-workflow visibility helpers."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_orchestration.workers.temporal.visibility as module

# ============================================================================
# Tests
# ============================================================================


def test_build_managed_control_visibility_projection_shapes_compact_state() -> None:
    projection = module.build_managed_control_visibility_projection(
        {
            'workflow_control_model': 'stateful_cycle',
            'status': 'running',
            'current_lane': 'delivery',
            'pending_lane_count': 2,
            'pending_lanes': [
                {
                    'lane': 'delivery',
                    'job_name': 'single-agent-cycle',
                    'invocation_trigger': 'periodic',
                    'invocation_reason': 'event_gap_reconcile',
                    'source_status': 'scheduled_reconcile',
                }
            ],
            'processed_lanes_total': 9,
            'available_controls': ['describe', 'enqueue_lane'],
            'cancel_requested': False,
            'retry_requested': True,
            'retry_reason': 'manual_retry',
            'last_lane_result': {
                'lane': 'delivery',
                'job_name': 'single-agent-cycle',
                'status': 'success',
                'exit_code': 0,
                'workflow_status': 'completed',
                'workflow_id': 'wf-1',
                'run_id': 'run-1',
                'elapsed_seconds': 1.5,
            },
        }
    )

    assert projection['pending_lane_count'] == 2
    assert projection['pending_lanes'][0]['lane'] == 'delivery'
    assert projection['available_controls'] == ['describe', 'enqueue_lane']
    assert projection['retry_requested'] is True
    assert projection['last_lane_result']['run_id'] == 'run-1'


def test_build_managed_control_search_attribute_values_and_restore_visibility() -> None:
    values = module.build_managed_control_search_attribute_values(
        {
            'job_name': 'single-agent-cycle',
            'schedule_id': 'di-effect-autonomy-single-agent-cycle',
            'workflow_control_model': 'stateful_cycle',
            'status': 'running',
            'current_lane': 'delivery',
            'pending_lane_count': 3,
            'processed_lanes_total': 12,
            'available_controls': ['describe', 'enqueue_lane'],
            'cancel_requested': True,
            'retry_requested': False,
            'last_lane_result': {
                'lane': 'delivery',
                'status': 'failed',
                'exit_code': 2,
            },
        }
    )

    restored = module.build_managed_control_visibility_from_search_attribute_values(values)

    assert values['DiEffectManagedJobName'] == 'single-agent-cycle'
    assert values['DiEffectManagedScheduleId'] == 'di-effect-autonomy-single-agent-cycle'
    assert values['DiEffectManagedPendingLaneCount'] == 3
    assert values['DiEffectManagedAvailableControls'] == ['describe', 'enqueue_lane']
    assert values['DiEffectManagedLastLane'] == 'delivery'
    assert values['DiEffectManagedLastLaneStatus'] == 'failed'
    assert values['DiEffectManagedLastLaneExitCode'] == 2
    assert restored['job_name'] == 'single-agent-cycle'
    assert restored['schedule_id'] == 'di-effect-autonomy-single-agent-cycle'
    assert restored['workflow_control_model'] == 'stateful_cycle'
    assert restored['pending_lane_count'] == 3
    assert restored['available_controls'] == ['describe', 'enqueue_lane']
    assert restored['cancel_requested'] is True
    assert restored['retry_requested'] is False
    assert restored['last_lane_result'] == {
        'lane': 'delivery',
        'status': 'failed',
        'exit_code': 2,
    }


def test_last_lane_search_attributes_are_unset_without_visible_lane_result() -> None:
    values = module.build_managed_control_search_attribute_values(
        {
            'job_name': 'single-agent-cycle',
            'workflow_control_model': 'stateful_cycle',
            'status': 'waiting',
            'pending_lane_count': 0,
            'processed_lanes_total': 0,
            'last_lane_result': {},
        }
    )

    restored = module.build_managed_control_visibility_from_search_attribute_values(values)

    assert values['DiEffectManagedLastLane'] is None
    assert values['DiEffectManagedLastLaneStatus'] is None
    assert values['DiEffectManagedLastLaneExitCode'] is None
    assert restored['last_lane_result'] == {}


def test_managed_control_search_attribute_specs_include_job_and_schedule() -> None:
    names = [spec['name'] for spec in module.managed_control_search_attribute_specs()]

    assert 'DiEffectManagedJobName' in names
    assert 'DiEffectManagedScheduleId' in names
    assert 'DiEffectManagedLastLaneStatus' in names
    assert 'DiEffectManagedLastLaneExitCode' in names
