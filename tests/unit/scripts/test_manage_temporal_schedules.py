"""Tests for scripts.maintenance.manage_temporal_schedules."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from datetime import timedelta
from types import SimpleNamespace

import pytest

from scripts.maintenance import manage_temporal_schedules as module
from tests._toml import write_toml_mapping_text_file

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
        skill_discovery={
            'report_present': True,
            'status': 'no_recent_signals',
            'inputs_status': 'degraded',
            'degraded_inputs': ['chronicle'],
        },
        skill_sync={
            'report_status': 'fresh',
            'age_minutes': 29,
            'open_skips': '12(fresh_open:12)',
            'top_skip': 'already_open:12',
        },
        refactor_sync={
            'report_status': 'fresh',
            'age_minutes': 174,
            'top_skip': 'destructive_create_limited:15',
        },
        exit_code=1,
    )
    summary = payload['summary']
    assert summary['expected_count'] == 3
    assert summary['present_count'] == 2
    assert summary['active_count'] == 1
    assert summary['schedule_healthy'] is False
    assert summary['healthy'] is False
    assert summary['skill_discovery_status'] == 'no_recent_signals'
    assert summary['skill_discovery_inputs_status'] == 'degraded'
    assert summary['skill_sync_status'] == 'fresh'
    assert summary['skill_sync_age_minutes'] == '29'
    assert summary['skill_sync_open_skips'] == '12(fresh_open:12)'
    assert summary['skill_sync_top_skip'] == 'already_open:12'
    assert summary['refactor_sync_status'] == 'fresh'
    assert summary['refactor_sync_age_minutes'] == '174'
    assert summary['refactor_sync_top_skip'] == 'destructive_create_limited:15'
    assert payload['artifact_health']['skill_discovery']['degraded_inputs'] == ['chronicle']
    assert payload['artifact_health']['skill_sync']['report_status'] == 'fresh'
    assert payload['artifact_health']['refactor_sync']['report_status'] == 'fresh'


def test_resolve_default_address_uses_repo_env_fallback(monkeypatch):
    monkeypatch.setitem(module._PROFILE['defaults'], 'address', '')  # noqa: SLF001
    monkeypatch.delenv('AUTONOMY_TEMPORAL_ADDRESS', raising=False)
    monkeypatch.setitem(
        module._REPO_ENV_DEFAULTS,  # noqa: SLF001
        'AUTONOMY_TEMPORAL_ADDRESS',
        'host.docker.internal:8233',
    )
    assert module._resolve_default_address() == 'host.docker.internal:8233'  # noqa: SLF001


def test_execute_returns_temporalio_unavailable(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'Client', None)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.learning_tune_bundle,
        'load_skill_discovery_health',
        lambda *, root: {
            'report_present': False,
            'status': 'missing',
            'inputs_status': 'missing',
            'degraded_inputs': [],
        },
    )
    monkeypatch.setattr(
        module.learning_tune_bundle,
        'describe_opportunity_sync_snapshot',
        lambda _summary: {
            'report_status': 'missing',
            'age_minutes': 'none',
            'top_skip': 'none',
        },
    )
    args = _args(action='doctor')
    payload = module._execute(args)  # noqa: SLF001
    assert payload['exit_code'] == 2
    assert 'temporalio_unavailable' in payload['issues']
    assert 'skill_discovery_report_missing' in payload['issues']


def test_run_emits_skill_discovery_summary(monkeypatch, tmp_path):
    emitted = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_repo_path', lambda root, raw: tmp_path / 'report.json')
    monkeypatch.setattr(
        module,
        '_execute',
        lambda _args: {
            'action': 'doctor',
            'exit_code': 1,
            'summary': {
                'expected_count': 5,
                'present_count': 4,
                'active_count': 4,
                'healthy': False,
                'skill_discovery_status': 'no_recent_signals',
                'skill_discovery_inputs_status': 'degraded',
                'skill_sync_status': 'fresh',
                'skill_sync_open_skips': '12(fresh_open:12)',
                'refactor_sync_status': 'fresh',
                'refactor_sync_top_skip': 'destructive_create_limited:15',
            },
        },
    )
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(SimpleNamespace(report_path='var/artifacts/autonomy/report.json'))  # noqa: SLF001

    assert exit_code == 1
    assert any(
        'Temporal schedules action=doctor exit_code=1 expected=5 present=4 active=4 healthy=no skill_discovery=no_recent_signals/degraded skill_sync=fresh/12(fresh_open:12) refactor_sync=fresh/destructive_create_limited:15'
        in line
        for line in emitted
    )


def test_run_emits_warning_suffix_when_summary_contains_warnings(monkeypatch, tmp_path):
    emitted = []
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, 'resolve_repo_path', lambda root, raw: tmp_path / 'report.json')
    monkeypatch.setattr(
        module,
        '_execute',
        lambda _args: {
            'action': 'doctor',
            'exit_code': 0,
            'summary': {
                'expected_count': 1,
                'present_count': 1,
                'active_count': 1,
                'healthy': True,
                'skill_discovery_status': 'opportunities_found',
                'skill_discovery_inputs_status': 'healthy',
                'skill_sync_status': 'fresh',
                'skill_sync_open_skips': '4(fresh_open:1, stale_open:1, unknown:2)',
                'refactor_sync_status': 'fresh',
                'refactor_sync_top_skip': 'destructive_create_limited:15',
                'warning_ids': ['skill_sync_unknown_open_skips_present'],
            },
        },
    )
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(SimpleNamespace(report_path='var/artifacts/autonomy/report.json'))  # noqa: SLF001

    assert exit_code == 0
    assert any('warnings=skill_sync_unknown_open_skips_present' in line for line in emitted)


def test_skill_discovery_doctor_issues_marks_degraded_inputs():
    issues = module.schedule_health.skill_discovery_doctor_issues(
        {
            'report_present': True,
            'status': 'no_recent_signals',
            'inputs_status': 'degraded',
            'degraded_inputs': ['chronicle'],
        }
    )

    assert issues == ['skill_discovery_inputs_degraded']


def test_skill_discovery_doctor_issues_ignores_warning_only_inputs():
    issues = module.schedule_health.skill_discovery_doctor_issues(
        {
            'report_present': True,
            'status': 'no_recent_signals',
            'inputs_status': 'warning',
            'degraded_inputs': ['assumptions_root', 'coverage_xml', 'tests_summary'],
            'warning_inputs': ['coverage_xml', 'tests_summary'],
            'advisory_inputs': ['assumptions_root'],
        }
    )

    assert issues == []


def test_skill_sync_doctor_warnings_mark_unknown_open_skips():
    warnings = module.schedule_health.skill_sync_doctor_warnings(
        {
            'report_status': 'fresh',
            'unknown_open_skip_count': 2,
            'open_skips': '4(fresh_open:1, stale_open:1, unknown:2)',
        }
    )

    assert warnings == ['skill_sync_unknown_open_skips_present']
    assert (
        module.schedule_health._skill_sync_doctor_issues(
            {
                'report_status': 'fresh',
                'unknown_open_skip_count': 2,
                'open_skips': '4(fresh_open:1, stale_open:1, unknown:2)',
            }
        )
        == []
    )


def test_skill_sync_doctor_warnings_ignore_fully_classified_open_skips():
    warnings = module.schedule_health.skill_sync_doctor_warnings(
        {
            'report_status': 'fresh',
            'unknown_open_skip_count': 0,
            'open_skips': '12(fresh_open:12)',
        }
    )

    assert warnings == []


def test_augment_job_metadata_projects_warning_inputs_without_degraded_field():
    metadata = module.schedule_health.augment_schedule_job_metadata(
        job_name='learning-tune',
        metadata={'lane': 'learning'},
        skill_discovery={
            'status': 'opportunities_found',
            'inputs_status': 'warning',
            'degraded_inputs': ['assumptions_root', 'coverage_xml', 'tests_summary'],
            'warning_inputs': ['coverage_xml', 'tests_summary'],
            'advisory_inputs': ['assumptions_root'],
        },
    )

    assert metadata['skill_discovery_status'] == 'opportunities_found'
    assert metadata['skill_discovery_inputs_status'] == 'warning'
    assert metadata['skill_discovery_warning_inputs'] == 'coverage_xml,tests_summary'
    assert metadata['skill_discovery_advisory_inputs'] == 'assumptions_root'
    assert 'skill_discovery_degraded_inputs' not in metadata


def test_augment_job_metadata_projects_refactor_sync_snapshot_for_learning_tune():
    metadata = module.schedule_health.augment_schedule_job_metadata(
        job_name='learning-tune',
        metadata={'lane': 'learning'},
        skill_discovery=None,
        refactor_sync={
            'report_status': 'fresh',
            'age_minutes': 174,
            'provider': 'control_plane',
            'execution_mode': 'dry-run',
            'apply_mode': 'full',
            'planned': '2',
            'refreshed': '0',
            'preview_actions': '2',
            'capacity_skips': '15(destructive_create_limited:15)',
            'converged_skips': '1(already_open:1)',
            'business_skips': '2(below_score_threshold:2)',
            'top_skip': 'destructive_create_limited:15',
        },
    )

    assert metadata['refactor_sync_status'] == 'fresh'
    assert metadata['refactor_sync_age_minutes'] == '174'
    assert metadata['refactor_sync_provider'] == 'control_plane'
    assert metadata['refactor_sync_mode'] == 'dry-run/full'
    assert metadata['refactor_sync_planned'] == '2'
    assert metadata['refactor_sync_refreshed'] == '0'
    assert metadata['refactor_sync_preview_actions'] == '2'
    assert metadata['refactor_sync_capacity_skips'] == '15(destructive_create_limited:15)'
    assert metadata['refactor_sync_converged_skips'] == '1(already_open:1)'
    assert metadata['refactor_sync_business_skips'] == '2(below_score_threshold:2)'
    assert metadata['refactor_sync_top_skip'] == 'destructive_create_limited:15'


def test_augment_job_metadata_projects_skill_sync_snapshot_for_learning_tune():
    metadata = module.schedule_health.augment_schedule_job_metadata(
        job_name='learning-tune',
        metadata={'lane': 'learning'},
        skill_discovery=None,
        skill_sync={
            'report_status': 'fresh',
            'age_minutes': 17,
            'provider': 'control_plane',
            'execution_mode': 'apply',
            'apply_mode': 'canary',
            'planned': '0',
            'refreshed': '1',
            'preview_actions': '0',
            'open_skips': '12(fresh_open:12)',
            'converged_skips': '12(already_open:12)',
            'top_skip': 'already_open:12',
        },
    )

    assert metadata['skill_sync_status'] == 'fresh'
    assert metadata['skill_sync_age_minutes'] == '17'
    assert metadata['skill_sync_provider'] == 'control_plane'
    assert metadata['skill_sync_mode'] == 'apply/canary'
    assert metadata['skill_sync_planned'] == '0'
    assert metadata['skill_sync_refreshed'] == '1'
    assert metadata['skill_sync_preview_actions'] == '0'
    assert metadata['skill_sync_open_skips'] == '12(fresh_open:12)'
    assert metadata['skill_sync_converged_skips'] == '12(already_open:12)'
    assert metadata['skill_sync_top_skip'] == 'already_open:12'


def test_build_payload_marks_overall_health_false_when_non_schedule_issues_exist():
    args = _args()
    payload = module._build_payload(  # noqa: SLF001
        action='doctor',
        args=args,
        issues=['skill_discovery_inputs_degraded'],
        errors=[],
        records=[
            {'schedule_id': 'a', 'present': True, 'paused': False},
        ],
        extra_present=[],
        ignored_jobs=[],
        skill_discovery={
            'report_present': True,
            'status': 'no_recent_signals',
            'inputs_status': 'degraded',
            'degraded_inputs': ['chronicle'],
        },
        exit_code=1,
    )

    summary = payload['summary']
    assert summary['schedule_healthy'] is True
    assert summary['healthy'] is False


def test_build_payload_keeps_health_true_when_only_warnings_exist():
    args = _args()
    payload = module._build_payload(  # noqa: SLF001
        action='doctor',
        args=args,
        warnings=['skill_sync_unknown_open_skips_present'],
        issues=[],
        errors=[],
        records=[{'schedule_id': 'a', 'present': True, 'paused': False}],
        extra_present=[],
        ignored_jobs=[],
        skill_discovery={
            'report_present': True,
            'status': 'opportunities_found',
            'inputs_status': 'healthy',
            'degraded_inputs': [],
        },
        skill_sync={
            'report_status': 'fresh',
            'unknown_open_skip_count': 2,
            'open_skips': '4(fresh_open:1, stale_open:1, unknown:2)',
            'top_skip': 'already_open:4',
        },
        exit_code=0,
    )

    summary = payload['summary']
    assert payload['warnings'] == ['skill_sync_unknown_open_skips_present']
    assert summary['warning_count'] == 1
    assert summary['warning_ids'] == ['skill_sync_unknown_open_skips_present']
    assert summary['schedule_healthy'] is True
    assert summary['healthy'] is True


def test_execute_surfaces_skill_sync_unknown_open_skip_warning_when_temporal_unavailable(
    monkeypatch, tmp_path
):
    monkeypatch.setattr(module, 'Client', None)
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(
        module.schedule_health,
        'load_schedule_artifact_health',
        lambda _root: {
            'skill_discovery': {
                'report_present': True,
                'status': 'opportunities_found',
                'inputs_status': 'healthy',
                'degraded_inputs': [],
            },
            'skill_sync': {
                'report_status': 'fresh',
                'unknown_open_skip_count': 2,
                'open_skips': '4(fresh_open:1, stale_open:1, unknown:2)',
            },
            'refactor_sync': {
                'report_status': 'fresh',
                'age_minutes': 174,
                'top_skip': 'destructive_create_limited:15',
            },
        },
    )
    args = _args(action='doctor')

    payload = module._execute(args)  # noqa: SLF001

    assert payload['exit_code'] == 2
    assert 'temporalio_unavailable' in payload['issues']
    assert payload['warnings'] == ['skill_sync_unknown_open_skips_present']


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
    assert schedule.action.memo.get('job_name') == 'learning-tune'
    assert schedule.action.static_summary.startswith('[general]')
    retry_policy = schedule.action.retry_policy
    assert retry_policy is not None
    assert int(retry_policy.maximum_attempts) >= 1


def test_schedule_spec_normalizes_job_name():
    args = _args()
    spec = module._schedule_spec(  # noqa: SLF001
        args=args,
        job_name='learning_tune',
        every_minutes=10,
        command=['python', '-m', 'x'],
        workflow_name='di-effect.learning-tune',
    )
    assert spec['job_name'] == 'learning-tune'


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


def test_build_learning_tune_command_uses_bundle_runner():
    command = module.learning_tune_bundle.build_bundle_command(
        profile='unattended',
        fail_fast=False,
    )
    assert command[:2] == [module.sys.executable, '-m']
    assert 'scripts.maintenance.run_opportunity_learning_tune' in command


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


def test_resolve_schedule_specs_learning_lane_routes_skill_sync_through_bundle():
    args = _args(
        temporal_jobs='single-agent-cycle,learning-tune,learning-memory-maintenance',
        cycle_executor_mode='full',
        enable_learning=True,
    )
    specs, _ignored = module._resolve_schedule_specs(args)  # noqa: SLF001

    assert [str(spec.get('job_name')) for spec in specs] == [
        'single-agent-cycle',
        'learning-tune',
        'learning-memory-maintenance',
    ]

    cycle_command = list(specs[0].get('command') or [])
    learning_tune_command = list(specs[1].get('command') or [])
    memory_command = list(specs[2].get('command') or [])

    assert '--disable-curator-role' in cycle_command
    assert learning_tune_command[:2] == [module.sys.executable, '-m']
    assert 'scripts.maintenance.run_opportunity_learning_tune' in learning_tune_command
    assert '--profile' in learning_tune_command
    assert 'unattended' in learning_tune_command
    assert memory_command[:2] == [module.sys.executable, '-m']
    assert 'scripts.maintenance.maintain_autonomy_memory' in memory_command


def test_resolve_schedule_specs_injects_skill_discovery_health_into_ui_metadata():
    args = _args(
        temporal_jobs='single-agent-cycle,opportunity-discovery,learning-tune,learning-memory-maintenance',
        cycle_executor_mode='full',
        enable_learning=True,
    )
    specs, _ignored = module._resolve_schedule_specs(  # noqa: SLF001
        args,
        skill_discovery={
            'status': 'no_recent_signals',
            'inputs_status': 'degraded',
            'degraded_inputs': ['chronicle', 'coverage_xml'],
            'blocking_inputs': ['chronicle'],
            'warning_inputs': ['coverage_xml'],
            'advisory_inputs': ['assumptions_root'],
        },
        skill_sync={
            'report_status': 'fresh',
            'age_minutes': 29,
            'provider': 'control_plane',
            'execution_mode': 'apply',
            'apply_mode': 'canary',
            'planned': '0',
            'refreshed': '1',
            'preview_actions': '0',
            'open_skips': '12(fresh_open:12)',
            'converged_skips': '12(already_open:12)',
            'top_skip': 'already_open:12',
        },
        refactor_sync={
            'report_status': 'fresh',
            'age_minutes': 174,
            'provider': 'control_plane',
            'execution_mode': 'dry-run',
            'apply_mode': 'full',
            'planned': '2',
            'refreshed': '0',
            'preview_actions': '2',
            'capacity_skips': '15(destructive_create_limited:15)',
            'top_skip': 'destructive_create_limited:15',
        },
    )

    spec_map = {str(spec.get('job_name')): spec for spec in specs}
    for name in ('single-agent-cycle', 'opportunity-discovery', 'learning-tune'):
        metadata = dict(spec_map[name].get('metadata') or {})
        assert metadata['skill_discovery_status'] == 'no_recent_signals'
        assert metadata['skill_discovery_inputs_status'] == 'degraded'
        assert metadata['skill_discovery_degraded_inputs'] == 'chronicle'
        assert metadata['skill_discovery_warning_inputs'] == 'coverage_xml'
        assert metadata['skill_discovery_advisory_inputs'] == 'assumptions_root'
    learning_tune_metadata = dict(spec_map['learning-tune'].get('metadata') or {})
    assert learning_tune_metadata['skill_sync_status'] == 'fresh'
    assert learning_tune_metadata['skill_sync_age_minutes'] == '29'
    assert learning_tune_metadata['skill_sync_provider'] == 'control_plane'
    assert learning_tune_metadata['skill_sync_mode'] == 'apply/canary'
    assert learning_tune_metadata['skill_sync_planned'] == '0'
    assert learning_tune_metadata['skill_sync_refreshed'] == '1'
    assert learning_tune_metadata['skill_sync_preview_actions'] == '0'
    assert learning_tune_metadata['skill_sync_open_skips'] == '12(fresh_open:12)'
    assert learning_tune_metadata['skill_sync_converged_skips'] == '12(already_open:12)'
    assert learning_tune_metadata['skill_sync_top_skip'] == 'already_open:12'
    assert learning_tune_metadata['refactor_sync_status'] == 'fresh'
    assert learning_tune_metadata['refactor_sync_age_minutes'] == '174'
    assert learning_tune_metadata['refactor_sync_provider'] == 'control_plane'
    assert learning_tune_metadata['refactor_sync_mode'] == 'dry-run/full'
    assert learning_tune_metadata['refactor_sync_planned'] == '2'
    assert learning_tune_metadata['refactor_sync_refreshed'] == '0'
    assert learning_tune_metadata['refactor_sync_preview_actions'] == '2'
    assert (
        learning_tune_metadata['refactor_sync_capacity_skips']
        == '15(destructive_create_limited:15)'
    )
    assert learning_tune_metadata['refactor_sync_top_skip'] == 'destructive_create_limited:15'

    memory_metadata = dict(spec_map['learning-memory-maintenance'].get('metadata') or {})
    assert 'skill_discovery_status' not in memory_metadata
    assert 'skill_sync_status' not in dict(spec_map['single-agent-cycle'].get('metadata') or {})
    assert 'skill_sync_status' not in dict(spec_map['opportunity-discovery'].get('metadata') or {})
    assert 'refactor_sync_status' not in dict(spec_map['single-agent-cycle'].get('metadata') or {})
    assert 'refactor_sync_status' not in dict(
        spec_map['opportunity-discovery'].get('metadata') or {}
    )
    assert 'skill_sync_status' not in memory_metadata
    assert 'refactor_sync_status' not in memory_metadata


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


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    profile_path = tmp_path / 'manage_temporal_schedules.toml'
    write_toml_mapping_text_file(
        profile_path,
        '\n'.join(
            [
                '[defaults]',
                'action = "doctor"',
                'address = "localhost:8233"',
                'namespace = ""',
                'task_queue = "di-effect-custom"',
                'workflow_name = ""',
                'schedule_prefix = ""',
                'temporal_jobs = ""',
                'profile = "weekly"',
                'cycle_stage = "architect"',
                'verify_mode = "full"',
                'cycle_executor_mode = "full"',
                'cycle_dry_run = true',
                'interval_minutes = 45',
                'enable_learning = false',
                'discovery_minutes = 240',
                'learning_minutes = 300',
                'execution_timeout_seconds = 2400',
                'start_timeout_seconds = 15',
                'overlap_policy = "buffer_one"',
                'catchup_window_seconds = 120',
                'report_path = ""',
                'require_present = false',
                'require_active = false',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('AUTONOMY_TEMPORAL_TASK_QUEUE', 'di-effect-env')
    monkeypatch.setenv('AUTONOMY_TEMPORAL_EXECUTION_TIMEOUT_SECONDS', '9999')
    monkeypatch.setenv('DI_EFFECT_MANAGE_TEMPORAL_SCHEDULES_PROFILE_PATH', str(profile_path))
    reloaded = importlib.reload(module)
    try:
        assert reloaded._DEFAULTS.action == 'doctor'  # noqa: SLF001
        assert reloaded._DEFAULTS.address == 'localhost:8233'  # noqa: SLF001
        assert reloaded._DEFAULTS.namespace == 'di-effect'  # noqa: SLF001
        assert reloaded._DEFAULTS.task_queue == 'di-effect-custom'  # noqa: SLF001
        assert (
            reloaded._DEFAULTS.workflow_name == reloaded.temporal_domain.DEFAULT_WORKFLOW_TEMPLATE
        )
        assert reloaded._DEFAULTS.schedule_prefix == reloaded.AUTONOMY_COMPOSE_PROJECT_NAME  # noqa: SLF001
        assert reloaded._DEFAULTS.temporal_jobs == ','.join(  # noqa: SLF001
            reloaded.ENABLED_JOB_NAMES + reloaded.UNSUPPORTED_JOB_NAMES
        )
        assert reloaded._DEFAULTS.profile == 'weekly'  # noqa: SLF001
        assert reloaded._DEFAULTS.cycle_stage == 'architect'  # noqa: SLF001
        assert reloaded._DEFAULTS.verify_mode == 'full'  # noqa: SLF001
        assert reloaded._DEFAULTS.cycle_executor_mode == 'full'  # noqa: SLF001
        assert reloaded._DEFAULTS.cycle_dry_run is True  # noqa: SLF001
        assert reloaded._DEFAULTS.interval_minutes == 45  # noqa: SLF001
        assert reloaded._DEFAULTS.enable_learning is False  # noqa: SLF001
        assert reloaded._DEFAULTS.discovery_minutes == 240  # noqa: SLF001
        assert reloaded._DEFAULTS.learning_minutes == 300  # noqa: SLF001
        assert reloaded._DEFAULTS.execution_timeout_seconds == 2400  # noqa: SLF001
        assert reloaded._DEFAULTS.start_timeout_seconds == 15  # noqa: SLF001
        assert reloaded._DEFAULTS.overlap_policy == 'buffer_one'  # noqa: SLF001
        assert reloaded._DEFAULTS.catchup_window_seconds == 120  # noqa: SLF001
        assert reloaded._DEFAULTS.report_path == reloaded.AUTONOMY_TEMPORAL_SCHEDULES_REPORT_JSON  # noqa: SLF001
        assert reloaded._DEFAULTS.require_present is False  # noqa: SLF001
        assert reloaded._DEFAULTS.require_active is False  # noqa: SLF001
    finally:
        monkeypatch.delenv('AUTONOMY_TEMPORAL_TASK_QUEUE', raising=False)
        monkeypatch.delenv('AUTONOMY_TEMPORAL_EXECUTION_TIMEOUT_SECONDS', raising=False)
        monkeypatch.delenv('DI_EFFECT_MANAGE_TEMPORAL_SCHEDULES_PROFILE_PATH', raising=False)
        importlib.reload(reloaded)


def test_module_defaults_can_load_autonomy_temporal_env(monkeypatch):
    monkeypatch.setenv('AUTONOMY_TEMPORAL_ADDRESS', 'host.docker.internal:7233')
    monkeypatch.setenv('AUTONOMY_TEMPORAL_NAMESPACE', 'di-effect-dev')
    monkeypatch.setenv('AUTONOMY_TEMPORAL_TASK_QUEUE', 'di-effect-custom')
    monkeypatch.setenv('AUTONOMY_TEMPORAL_WORKFLOW_NAME', 'custom.{job_name}')
    monkeypatch.setenv('AUTONOMY_TEMPORAL_JOBS', 'single-agent-cycle,learning-tune')
    monkeypatch.setenv('AUTONOMY_PROFILE', 'weekly')
    monkeypatch.setenv('AUTONOMY_CYCLE_STAGE', 'architect')
    monkeypatch.setenv('AUTONOMY_VERIFY_MODE', 'full')
    monkeypatch.setenv('AUTONOMY_CYCLE_EXECUTOR_MODE', 'full')
    monkeypatch.setenv('AUTONOMY_INTERVAL_MINUTES', '45')
    monkeypatch.setenv('AUTONOMY_ENABLE_LEARNING', 'false')
    monkeypatch.setenv('AUTONOMY_DISCOVERY_MINUTES', '240')
    monkeypatch.setenv('AUTONOMY_LEARNING_MINUTES', '300')
    monkeypatch.setenv('AUTONOMY_TEMPORAL_EXECUTION_TIMEOUT_SECONDS', '4200')
    monkeypatch.setenv('AUTONOMY_TEMPORAL_START_TIMEOUT_SECONDS', '15')
    monkeypatch.setenv('AUTONOMY_TEMPORAL_OVERLAP_POLICY', 'buffer_one')
    monkeypatch.setenv('AUTONOMY_TEMPORAL_CATCHUP_WINDOW_SECONDS', '120')
    reloaded = importlib.reload(module)
    try:
        assert reloaded._DEFAULTS.address == 'host.docker.internal:7233'  # noqa: SLF001
        assert reloaded._DEFAULTS.namespace == 'di-effect-dev'  # noqa: SLF001
        assert reloaded._DEFAULTS.task_queue == 'di-effect-custom'  # noqa: SLF001
        assert reloaded._DEFAULTS.workflow_name == 'custom.{job_name}'  # noqa: SLF001
        assert reloaded._DEFAULTS.temporal_jobs == 'single-agent-cycle,learning-tune'  # noqa: SLF001
        assert reloaded._DEFAULTS.profile == 'weekly'  # noqa: SLF001
        assert reloaded._DEFAULTS.cycle_stage == 'architect'  # noqa: SLF001
        assert reloaded._DEFAULTS.verify_mode == 'full'  # noqa: SLF001
        assert reloaded._DEFAULTS.cycle_executor_mode == 'full'  # noqa: SLF001
        assert reloaded._DEFAULTS.interval_minutes == 45  # noqa: SLF001
        assert reloaded._DEFAULTS.enable_learning is False  # noqa: SLF001
        assert reloaded._DEFAULTS.discovery_minutes == 240  # noqa: SLF001
        assert reloaded._DEFAULTS.learning_minutes == 300  # noqa: SLF001
        assert reloaded._DEFAULTS.execution_timeout_seconds == 4200  # noqa: SLF001
        assert reloaded._DEFAULTS.start_timeout_seconds == 15  # noqa: SLF001
        assert reloaded._DEFAULTS.overlap_policy == 'buffer_one'  # noqa: SLF001
        assert reloaded._DEFAULTS.catchup_window_seconds == 120  # noqa: SLF001
    finally:
        monkeypatch.delenv('AUTONOMY_TEMPORAL_ADDRESS', raising=False)
        monkeypatch.delenv('AUTONOMY_TEMPORAL_NAMESPACE', raising=False)
        monkeypatch.delenv('AUTONOMY_TEMPORAL_TASK_QUEUE', raising=False)
        monkeypatch.delenv('AUTONOMY_TEMPORAL_WORKFLOW_NAME', raising=False)
        monkeypatch.delenv('AUTONOMY_TEMPORAL_JOBS', raising=False)
        monkeypatch.delenv('AUTONOMY_PROFILE', raising=False)
        monkeypatch.delenv('AUTONOMY_CYCLE_STAGE', raising=False)
        monkeypatch.delenv('AUTONOMY_VERIFY_MODE', raising=False)
        monkeypatch.delenv('AUTONOMY_CYCLE_EXECUTOR_MODE', raising=False)
        monkeypatch.delenv('AUTONOMY_INTERVAL_MINUTES', raising=False)
        monkeypatch.delenv('AUTONOMY_ENABLE_LEARNING', raising=False)
        monkeypatch.delenv('AUTONOMY_DISCOVERY_MINUTES', raising=False)
        monkeypatch.delenv('AUTONOMY_LEARNING_MINUTES', raising=False)
        monkeypatch.delenv('AUTONOMY_TEMPORAL_EXECUTION_TIMEOUT_SECONDS', raising=False)
        monkeypatch.delenv('AUTONOMY_TEMPORAL_START_TIMEOUT_SECONDS', raising=False)
        monkeypatch.delenv('AUTONOMY_TEMPORAL_OVERLAP_POLICY', raising=False)
        monkeypatch.delenv('AUTONOMY_TEMPORAL_CATCHUP_WINDOW_SECONDS', raising=False)
        importlib.reload(reloaded)
