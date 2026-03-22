"""Tests for scripts.maintenance.manage_temporal_schedules."""

# ============================================================================
# Imports
# ============================================================================

from datetime import timedelta
from types import SimpleNamespace

import pytest

from scripts.maintenance import manage_temporal_schedules as module

# ============================================================================
# Helpers
# ============================================================================


def _args(**overrides):  # noqa: ANN001
    defaults = dict(vars(module._DEFAULTS))  # noqa: SLF001
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


# ============================================================================
# Tests
# ============================================================================


def test_resolve_schedule_specs_filters_unsupported_once_job():
    args = _args(temporal_jobs='single_agent_cycle,single_agent_cycle_once')
    specs, ignored = module._resolve_schedule_specs(args)  # noqa: SLF001
    names = [str(spec.get('job_name')) for spec in specs]
    assert names == ['single-agent-cycle']
    assert ignored == [
        {'job_name': 'single-agent-cycle-once', 'reason': 'unsupported_in_periodic_schedule'}
    ]


def test_resolve_schedule_specs_respects_learning_flag():
    args = _args(
        temporal_jobs='single_agent_cycle,learning_tune',
        enable_learning=False,
    )
    specs, _ignored = module._resolve_schedule_specs(args)  # noqa: SLF001
    assert [str(spec.get('job_name')) for spec in specs] == ['single-agent-cycle']


def test_resolve_schedule_specs_external_discovery_disables_inline_scout():
    args = _args(temporal_jobs='single-agent-cycle,opportunity-discovery', discovery_minutes=240)
    specs, _ignored = module._resolve_schedule_specs(args)  # noqa: SLF001
    assert [str(spec.get('job_name')) for spec in specs] == [
        'single-agent-cycle',
        'opportunity-discovery',
    ]
    cycle = specs[0]
    discovery = specs[1]
    cycle_command = list(cycle.get('command') or [])
    discovery_command = list(discovery.get('command') or [])
    assert '--disable-opportunity-discovery' in cycle_command
    assert '--disable-scout-role' in cycle_command
    assert '--disable-curator-role' not in cycle_command
    assert '--stage' in discovery_command
    assert 'scout' in discovery_command
    assert int(discovery.get('every_minutes') or 0) == 240


def test_build_payload_summary_counts():
    args = _args()
    payload = module._build_payload(  # noqa: SLF001
        action='doctor',
        args=args,
        issues=['required_schedules_missing'],
        errors=[],
        records=[
            {'schedule_id': 'a', 'present': True, 'paused': False},
            {'schedule_id': 'b', 'present': False, 'paused': False},
            {'schedule_id': 'c', 'present': True, 'paused': True},
        ],
        extra_present=['x'],
        ignored_jobs=[],
        exit_code=1,
    )
    summary = payload['summary']
    assert summary['expected_count'] == 3
    assert summary['present_count'] == 2
    assert summary['active_count'] == 1
    assert summary['healthy'] is False


def test_execute_returns_temporalio_unavailable(monkeypatch):
    monkeypatch.setattr(module, 'Client', None)
    args = _args(action='doctor')
    payload = module._execute(args)  # noqa: SLF001
    assert payload['exit_code'] == 2
    assert 'temporalio_unavailable' in payload['issues']


def test_build_temporal_schedule_sets_workflow_id():
    if (
        module.Schedule is None
        or module.ScheduleActionStartWorkflow is None
        or module.SchedulePolicy is None
        or module.ScheduleOverlapPolicy is None
        or module.ScheduleSpec is None
        or module.ScheduleIntervalSpec is None
        or module.ScheduleState is None
    ):
        pytest.skip('temporalio schedule types unavailable')
    args = _args()
    spec = module._schedule_spec(  # noqa: SLF001
        args=args,
        job_name='learning_tune',
        every_minutes=10,
        command=['python', '-m', 'x'],
        workflow_name='di-effect.learning-tune',
    )
    schedule = module._build_temporal_schedule(args=args, spec=spec)  # noqa: SLF001
    assert schedule.action.id == 'di-effect-autonomy-learning-tune-workflow'
    assert schedule.policy.overlap == module.ScheduleOverlapPolicy.SKIP
    assert schedule.policy.catchup_window == timedelta(seconds=1)
    assert schedule.action.run_timeout is not None
    assert schedule.action.task_timeout is not None
    assert schedule.action.memo.get('job_name') == 'learning_tune'
    assert schedule.action.static_summary.startswith('[general]')
    retry_policy = schedule.action.retry_policy
    assert retry_policy is not None
    assert int(retry_policy.maximum_attempts) >= 1


def test_build_cycle_command_uses_stage_flag():
    args = _args(cycle_stage='architect')
    command = module._build_cycle_command(args)  # noqa: SLF001
    assert '--stage' in command
    assert '--phase' not in command
    assert 'architect' in command


def test_build_cycle_command_includes_executor_mode():
    args = _args(cycle_executor_mode='scheduled')
    command = module._build_cycle_command(args)  # noqa: SLF001
    assert '--cycle-executor-mode' not in command
    assert '--executor-mode' in command
    assert 'scheduled' in command
    assert '--disable-opportunity-discovery' not in command


def test_build_cycle_command_can_disable_curator_role():
    args = _args(cycle_executor_mode='full')
    command = module._build_cycle_command(args, disable_curator_role=True)  # noqa: SLF001
    assert '--disable-curator-role' in command


def test_resolve_schedule_specs_learning_lane_disables_inline_curator():
    args = _args(
        temporal_jobs='single-agent-cycle,learning-tune',
        cycle_executor_mode='full',
        enable_learning=True,
    )
    specs, _ignored = module._resolve_schedule_specs(args)  # noqa: SLF001
    cycle = specs[0]
    cycle_command = list(cycle.get('command') or [])
    assert '--disable-curator-role' in cycle_command


def test_resolve_catchup_window_seconds_zero_disables_backfill():
    args = _args(execution_timeout_seconds=1200, catchup_window_seconds=0)
    resolved = module._resolve_catchup_window_seconds(args=args, every_minutes=60)  # noqa: SLF001
    assert resolved == 1


def test_resolve_catchup_window_seconds_uses_explicit_value():
    args = _args(catchup_window_seconds=777)
    resolved = module._resolve_catchup_window_seconds(args=args, every_minutes=10)  # noqa: SLF001
    assert resolved == 777


def test_resolve_cycle_executor_mode_rejects_invalid_value():
    with pytest.raises(module.typer.BadParameter):
        module._resolve_cycle_executor_mode('invalid')  # noqa: SLF001


def test_resolve_schedule_workflow_name_from_template():
    args = _args(workflow_name='di-effect.{job_name}')
    resolved = module._resolve_schedule_workflow_name(  # noqa: SLF001
        args=args,
        job_name='learning_tune',
    )
    assert resolved == 'di-effect.learning-tune'


def test_resolve_schedule_workflow_name_legacy_command_maps_to_job():
    args = _args(workflow_name='di-effect.command')
    resolved = module._resolve_schedule_workflow_name(  # noqa: SLF001
        args=args,
        job_name='opportunity-discovery',
    )
    assert resolved == 'di-effect.opportunity-discovery'


def test_schedule_spec_embeds_temporal_contract():
    args = _args(execution_timeout_seconds=1800)
    spec = module._schedule_spec(  # noqa: SLF001
        args=args,
        job_name='opportunity-discovery',
        every_minutes=120,
        command=['python', '-m', 'x'],
        workflow_name='di-effect.opportunity-discovery',
    )
    contract = dict(spec.get('temporal_contract') or {})
    assert int(contract.get('run_timeout_seconds', 0)) >= 1800
    assert int(contract.get('task_timeout_seconds', 0)) > 0
    retry = dict(contract.get('retry') or {})
    assert int(retry.get('maximum_attempts', 0)) >= 1
