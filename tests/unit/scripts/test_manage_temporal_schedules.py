"""Tests for scripts.maintenance.manage_temporal_schedules."""

# ============================================================================
# Imports
# ============================================================================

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
    assert names == ['single_agent_cycle']
    assert ignored == [
        {'job_name': 'single_agent_cycle_once', 'reason': 'unsupported_in_periodic_schedule'}
    ]


def test_resolve_schedule_specs_respects_dirty_and_learning_flags():
    args = _args(
        temporal_jobs='single_agent_cycle,dirty_poll,learning_tune',
        enable_dirty_poll=False,
        enable_learning=False,
    )
    specs, _ignored = module._resolve_schedule_specs(args)  # noqa: SLF001
    assert [str(spec.get('job_name')) for spec in specs] == ['single_agent_cycle']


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
        or module.ScheduleSpec is None
        or module.ScheduleIntervalSpec is None
        or module.ScheduleState is None
    ):
        pytest.skip('temporalio schedule types unavailable')
    args = _args()
    spec = {'job_name': 'dirty_poll', 'every_minutes': 10, 'command': ['python', '-m', 'x']}
    schedule = module._build_temporal_schedule(args=args, spec=spec)  # noqa: SLF001
    assert schedule.action.id == 'di-effect-autonomy-dirty-poll-workflow'


def test_build_cycle_command_uses_stage_flag():
    args = _args(cycle_stage='architect')
    command = module._build_cycle_command(args)  # noqa: SLF001
    assert '--stage' in command
    assert '--phase' not in command
    assert 'architect' in command
