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
    spec = {'job_name': 'learning_tune', 'every_minutes': 10, 'command': ['python', '-m', 'x']}
    schedule = module._build_temporal_schedule(args=args, spec=spec)  # noqa: SLF001
    assert schedule.action.id == 'di-effect-autonomy-learning-tune-workflow'
    assert schedule.policy.overlap == module.ScheduleOverlapPolicy.SKIP
    assert schedule.policy.catchup_window == timedelta(seconds=600)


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


def test_resolve_catchup_window_seconds_caps_to_execution_timeout():
    args = _args(execution_timeout_seconds=1200, catchup_window_seconds=0)
    resolved = module._resolve_catchup_window_seconds(args=args, every_minutes=60)  # noqa: SLF001
    assert resolved == 1200


def test_resolve_catchup_window_seconds_uses_explicit_value():
    args = _args(catchup_window_seconds=777)
    resolved = module._resolve_catchup_window_seconds(args=args, every_minutes=10)  # noqa: SLF001
    assert resolved == 777


def test_resolve_cycle_executor_mode_rejects_invalid_value():
    with pytest.raises(module.typer.BadParameter):
        module._resolve_cycle_executor_mode('invalid')  # noqa: SLF001
