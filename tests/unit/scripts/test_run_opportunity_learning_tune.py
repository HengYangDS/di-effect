"""Tests for scripts.maintenance.run_opportunity_learning_tune."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
from datetime import datetime
from datetime import timedelta
from datetime import timezone
from types import SimpleNamespace

from scripts.maintenance import run_opportunity_learning_tune as module

# ============================================================================
# Tests
# ============================================================================


def _write_sync_report(  # noqa: ANN001
    root,
    *,
    report_relative_path=None,
    generated_at=None,
    apply=True,
    apply_mode='canary',
    work_provider='control_plane',
    planned_actions=0,
    refresh_planned=0,
    skipped_opportunities=0,
    failed_actions=0,
    skip_reasons=None,
    open_task_stale_hours=72,
    planning_skipped=None,
    actions=None,
):
    report_path = root / str(report_relative_path or module.SKILLS_OPPORTUNITY_TASKS_JSON)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(
        json.dumps(
            {
                'generated_at': generated_at
                or datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                'apply': apply,
                'inputs': {
                    'apply_mode': apply_mode,
                    'open_task_stale_hours': open_task_stale_hours,
                    'work_provider': work_provider,
                },
                'metrics': {
                    'planned_actions': planned_actions,
                    'skipped_opportunities': skipped_opportunities,
                    'failed_actions': failed_actions,
                },
                'planning': {
                    'refresh_planned': refresh_planned,
                    'skip_reasons': skip_reasons or {},
                    'skipped': planning_skipped or [],
                    'skipped_total': skipped_opportunities,
                },
                'actions': actions or [],
            },
            ensure_ascii=True,
        )
        + '\n',
        encoding='utf-8',
    )
    return report_path


def _write_opportunity_report(  # noqa: ANN001
    root,
    *,
    generated_at=None,
    status='opportunities_found',
    degraded_inputs=None,
    input_status_overrides=None,
):
    report_path = root / module.SKILLS_OPPORTUNITIES_JSON
    report_path.parent.mkdir(parents=True, exist_ok=True)
    degraded = set(degraded_inputs or [])
    overrides = dict(input_status_overrides or {})
    input_health = {}
    for name in (
        'events_log',
        'assumptions_root',
        'tests_summary',
        'coverage_xml',
        'sync_task_report',
    ):
        status_value = str(overrides.get(name) or ('missing' if name in degraded else 'recent'))
        input_health[name] = {'status': status_value}
    report_path.write_text(
        json.dumps(
            {
                'generated_at': generated_at
                or datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
                'diagnostics': {
                    'status': status,
                    'input_health': input_health,
                },
                'opportunities': [],
            },
            ensure_ascii=True,
        )
        + '\n',
        encoding='utf-8',
    )
    return report_path


def test_build_commands_includes_skill_and_refactor_tune_steps():
    commands = module._build_commands(profile='supervised')  # noqa: SLF001

    assert [row['label'] for row in commands] == [
        'Tune skill opportunity weights',
        'Discover skill opportunities',
        'Tune skill sync policy',
        'Tune refactor opportunity weights',
        'Tune refactor sync policy',
        'Sync skill evolution tasks',
    ]
    assert commands == [
        {
            'label': 'Tune skill opportunity weights',
            'command': [
                module.sys.executable,
                '-m',
                'scripts.maintenance.tune_skill_opportunity_weights',
                '--profile',
                'supervised',
            ],
        },
        {
            'label': 'Discover skill opportunities',
            'command': [
                module.sys.executable,
                '-m',
                'scripts.maintenance.discover_skill_opportunities',
            ],
        },
        {
            'label': 'Tune skill sync policy',
            'command': [
                module.sys.executable,
                '-m',
                'scripts.maintenance.tune_skill_sync_policy',
                '--profile',
                'supervised',
            ],
        },
        {
            'label': 'Tune refactor opportunity weights',
            'command': [
                module.sys.executable,
                '-m',
                'scripts.maintenance.tune_refactor_opportunity_weights',
                '--profile',
                'supervised',
            ],
        },
        {
            'label': 'Tune refactor sync policy',
            'command': [
                module.sys.executable,
                '-m',
                'scripts.maintenance.tune_refactor_sync_policy',
                '--profile',
                'supervised',
            ],
        },
        {
            'label': 'Sync skill evolution tasks',
            'command': [
                module.sys.executable,
                '-m',
                'scripts.maintenance.sync_skill_evolution_tasks',
                '--apply',
                '--policy-json',
                module.SKILLS_OPPORTUNITY_SYNC_POLICY_JSON,
            ],
        },
    ]


def test_build_bundle_command_emits_explicit_keep_going_flag():
    command = module.build_bundle_command(profile='unattended', fail_fast=False)
    assert command == [
        module.sys.executable,
        '-m',
        'scripts.maintenance.run_opportunity_learning_tune',
        '--profile',
        'unattended',
        '--keep-going',
    ]


def test_build_commands_uses_canary_sync_for_unattended_profile():
    commands = module._build_commands(profile='unattended')  # noqa: SLF001
    sync_command = next(
        item['command'] for item in commands if item['label'] == module.SYNC_SKILL_TASKS_LABEL
    )
    assert sync_command == [
        module.sys.executable,
        '-m',
        'scripts.maintenance.sync_skill_evolution_tasks',
        '--apply',
        '--policy-json',
        module.SKILLS_OPPORTUNITY_SYNC_POLICY_JSON,
        '--apply-mode',
        'canary',
        '--canary-create-limit',
        '1',
    ]


def test_load_skill_discovery_health_reads_degraded_inputs(tmp_path):
    _write_opportunity_report(
        tmp_path,
        status='no_recent_signals',
        degraded_inputs=['events_log', 'coverage_xml'],
    )

    health = module.load_skill_discovery_health(root=tmp_path)

    assert health['report_present'] is True
    assert health['status'] == 'no_recent_signals'
    assert health['inputs_status'] == 'degraded'
    assert health['degraded_inputs'] == ['events_log', 'coverage_xml']
    assert health['blocking_inputs'] == ['events_log']
    assert health['warning_inputs'] == ['coverage_xml']
    assert health['selected_domain_count'] == 0


def test_load_skill_discovery_health_classifies_warning_only_inputs(tmp_path):
    _write_opportunity_report(
        tmp_path,
        status='opportunities_found',
        degraded_inputs=['assumptions_root', 'coverage_xml', 'tests_summary'],
        input_status_overrides={'assumptions_root': 'empty'},
    )

    health = module.load_skill_discovery_health(root=tmp_path)

    assert health['report_present'] is True
    assert health['status'] == 'opportunities_found'
    assert health['inputs_status'] == 'warning'
    assert health['degraded_inputs'] == ['assumptions_root', 'tests_summary', 'coverage_xml']
    assert health['blocking_inputs'] == []
    assert health['warning_inputs'] == ['tests_summary', 'coverage_xml']
    assert health['advisory_inputs'] == ['assumptions_root']


def test_load_skill_discovery_health_downgrades_empty_assumptions_root_to_advisory(tmp_path):
    _write_opportunity_report(
        tmp_path,
        status='opportunities_found',
        degraded_inputs=['assumptions_root'],
        input_status_overrides={'assumptions_root': 'empty'},
    )

    health = module.load_skill_discovery_health(root=tmp_path)

    assert health['report_present'] is True
    assert health['status'] == 'opportunities_found'
    assert health['inputs_status'] == 'healthy'
    assert health['degraded_inputs'] == ['assumptions_root']
    assert health['blocking_inputs'] == []
    assert health['warning_inputs'] == []
    assert health['advisory_inputs'] == ['assumptions_root']


def test_load_skill_discovery_health_marks_missing_report(tmp_path):
    health = module.load_skill_discovery_health(root=tmp_path)

    assert health['report_present'] is False
    assert health['status'] == 'missing'
    assert health['inputs_status'] == 'missing'
    assert health['advisory_inputs'] == []


def test_load_skill_sync_summary_reads_top_skip_reason(tmp_path):
    _write_sync_report(
        tmp_path,
        apply=True,
        apply_mode='canary',
        work_provider='control_plane',
        planned_actions=0,
        refresh_planned=1,
        skipped_opportunities=12,
        failed_actions=0,
        skip_reasons={'already_open': 12, 'below_roi': 2},
        actions=[],
    )

    summary = module.load_skill_sync_summary(root=tmp_path)

    assert summary['report_present'] is True
    assert summary['work_provider'] == 'control_plane'
    assert summary['apply'] is True
    assert summary['apply_mode'] == 'canary'
    assert summary['planned_actions'] == 0
    assert summary['refresh_planned'] == 1
    assert summary['preview_actions'] == 0
    assert summary['skipped_opportunities'] == 12
    assert summary['top_skip_reason'] == 'already_open'
    assert summary['top_skip_count'] == 12
    assert summary['top_skip_summary'] == 'already_open:12'
    assert summary['capacity_skip_count'] == 0
    assert summary['capacity_top_skip_summary'] == 'none'
    assert summary['converged_skip_count'] == 12
    assert summary['converged_top_skip_summary'] == 'already_open:12'
    assert summary['open_skip_count'] == 12
    assert summary['fresh_open_skip_count'] == 0
    assert summary['stale_open_skip_count'] == 0
    assert summary['unknown_open_skip_count'] == 12
    assert summary['open_skip_summary'] == '12(unknown:12)'
    assert summary['business_skip_count'] == 2
    assert summary['business_top_skip_summary'] == 'below_roi:2'


def test_load_skill_sync_summary_surfaces_open_skip_breakdown(tmp_path):
    _write_sync_report(
        tmp_path,
        apply=True,
        apply_mode='canary',
        skipped_opportunities=5,
        skip_reasons={'already_open': 4, 'below_roi': 1},
        planning_skipped=[
            {'reason': 'already_open', 'age_hours': 12.5},
            {'reason': 'already_open', 'age_hours': 84.0},
            {'reason': 'already_open'},
            {'reason': 'below_roi', 'age_hours': 90.0},
        ],
    )

    summary = module.load_skill_sync_summary(root=tmp_path)

    assert summary['open_skip_count'] == 4
    assert summary['fresh_open_skip_count'] == 1
    assert summary['stale_open_skip_count'] == 1
    assert summary['unknown_open_skip_count'] == 2
    assert summary['open_skip_summary'] == '4(fresh_open:1, stale_open:1, unknown:2)'


def test_load_skill_sync_summary_counts_preview_actions_from_dry_run_report(tmp_path):
    _write_sync_report(
        tmp_path,
        apply=False,
        apply_mode='full',
        planned_actions=2,
        refresh_planned=1,
        skipped_opportunities=1,
        skip_reasons={'already_open': 1},
        actions=[
            {'status': 'planned'},
            {'status': 'planned'},
            {'status': 'failed'},
        ],
    )

    summary = module.load_skill_sync_summary(root=tmp_path)

    assert summary['apply'] is False
    assert summary['planned_actions'] == 2
    assert summary['refresh_planned'] == 1
    assert summary['preview_actions'] == 2


def test_load_refactor_sync_summary_reads_preview_and_bucketed_skips(tmp_path):
    _write_sync_report(
        tmp_path,
        report_relative_path=module.REFACTOR_OPPORTUNITY_TASKS_JSON,
        apply=False,
        apply_mode='full',
        work_provider='control_plane',
        planned_actions=3,
        refresh_planned=1,
        skipped_opportunities=8,
        skip_reasons={
            'destructive_create_limited': 4,
            'already_open': 2,
            'below_priority_threshold': 1,
            'invalid_payload': 1,
        },
        actions=[
            {'status': 'planned'},
            {'status': 'planned'},
            {'status': 'planned'},
        ],
    )

    summary = module.load_refactor_sync_summary(root=tmp_path)

    assert summary['report_present'] is True
    assert summary['report_path'] == str(tmp_path / module.REFACTOR_OPPORTUNITY_TASKS_JSON)
    assert summary['work_provider'] == 'control_plane'
    assert summary['apply'] is False
    assert summary['apply_mode'] == 'full'
    assert summary['planned_actions'] == 3
    assert summary['refresh_planned'] == 1
    assert summary['preview_actions'] == 3
    assert summary['top_skip_reason'] == 'destructive_create_limited'
    assert summary['top_skip_summary'] == 'destructive_create_limited:4'
    assert summary['capacity_skip_count'] == 4
    assert summary['capacity_top_skip_summary'] == 'destructive_create_limited:4'
    assert summary['converged_skip_count'] == 2
    assert summary['converged_top_skip_summary'] == 'already_open:2'
    assert summary['business_skip_count'] == 1
    assert summary['business_top_skip_summary'] == 'below_priority_threshold:1'
    assert summary['other_skip_count'] == 1
    assert summary['other_top_skip_summary'] == 'invalid_payload:1'


def test_load_refactor_sync_summary_marks_missing_report(tmp_path):
    summary = module.load_refactor_sync_summary(root=tmp_path)

    assert summary['report_present'] is False
    assert summary['report_path'] == str(tmp_path / module.REFACTOR_OPPORTUNITY_TASKS_JSON)
    assert summary['generated_at'] == ''
    assert summary['planned_actions'] == 0
    assert summary['refresh_planned'] == 0
    assert summary['preview_actions'] == 0
    assert summary['top_skip_summary'] == 'none'
    assert summary['capacity_top_skip_summary'] == 'none'
    assert summary['converged_top_skip_summary'] == 'none'
    assert summary['business_top_skip_summary'] == 'none'
    assert summary['open_skip_summary'] == '0(none)'
    assert summary['other_top_skip_summary'] == 'none'


def test_summarize_skip_reasons_splits_capacity_business_and_other():
    summary = module.learning_tune_runtime._summarize_skip_reasons(  # noqa: SLF001
        {
            'destructive_create_limited': 15,
            'max_actions_reached': 3,
            'already_open': 2,
            'below_score_threshold': 1,
            'invalid_payload': 4,
        }
    )

    assert summary['top_skip_reason'] == 'destructive_create_limited'
    assert summary['top_skip_count'] == 15
    assert summary['capacity_skip_count'] == 18
    assert summary['capacity_top_skip_reason'] == 'destructive_create_limited'
    assert summary['capacity_top_skip_summary'] == 'destructive_create_limited:15'
    assert summary['converged_skip_count'] == 2
    assert summary['converged_top_skip_reason'] == 'already_open'
    assert summary['converged_top_skip_summary'] == 'already_open:2'
    assert summary['business_skip_count'] == 1
    assert summary['business_top_skip_reason'] == 'below_score_threshold'
    assert summary['business_top_skip_summary'] == 'below_score_threshold:1'
    assert summary['other_skip_count'] == 4
    assert summary['other_top_skip_reason'] == 'invalid_payload'
    assert summary['other_top_skip_summary'] == 'invalid_payload:4'


def test_run_fail_fast_stops_after_first_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    calls = []
    emitted = []

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        calls.append((label, list(command), cwd))
        return 1 if label == 'Tune skill opportunity weights' else 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(profile='unattended', fail_fast=True)
    )

    assert exit_code == 1
    assert [item[0] for item in calls] == ['Tune skill opportunity weights']
    assert any('profile=unattended' in line for line in emitted)
    assert any('failed=1' in line for line in emitted)


def test_run_keep_going_runs_all_steps_after_non_fatal_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    calls = []
    emitted = []

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        calls.append((label, list(command), cwd))
        if label == module.DISCOVER_SKILL_OPPORTUNITIES_LABEL:
            _write_opportunity_report(tmp_path)
        if label == 'Tune skill sync policy':
            return 1
        if label == module.SYNC_SKILL_TASKS_LABEL:
            _write_sync_report(
                tmp_path,
                planned_actions=0,
                refresh_planned=1,
                skipped_opportunities=2,
                skip_reasons={'already_open': 2},
                planning_skipped=[
                    {'reason': 'already_open', 'age_hours': 8.0},
                    {'reason': 'already_open', 'age_hours': 18.0},
                ],
                actions=[],
            )
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(profile='interactive', fail_fast=False)
    )

    assert exit_code == 1
    assert [item[0] for item in calls] == [
        'Tune skill opportunity weights',
        module.DISCOVER_SKILL_OPPORTUNITIES_LABEL,
        'Tune skill sync policy',
        'Tune refactor opportunity weights',
        'Tune refactor sync policy',
        'Sync skill evolution tasks',
    ]
    assert all(item[2] == tmp_path for item in calls)
    assert any('commands=6' in line for line in emitted)
    assert any('failed=1' in line for line in emitted)
    assert any('discovery_report=fresh' in line for line in emitted)
    assert any('discovery_inputs=healthy' in line for line in emitted)
    assert any('discovery_status=opportunities_found' in line for line in emitted)
    assert any('sync_report=fresh' in line for line in emitted)
    assert any(
        'Opportunity sync summary: provider=control_plane, mode=apply/canary, planned=0, refreshed=1, preview_actions=0, skipped=2, open_skips=2(fresh_open:2), capacity_skips=0(none), converged_skips=2(already_open:2), business_skips=0(none), top_skip=already_open:2'
        in line
        for line in emitted
    )
    assert any('sync_planned=0' in line for line in emitted)
    assert any('sync_refreshed=1' in line for line in emitted)
    assert any('sync_preview_actions=0' in line for line in emitted)
    assert any('sync_open_skips=2(fresh_open:2)' in line for line in emitted)
    assert any('sync_capacity_skips=0(none)' in line for line in emitted)
    assert any('sync_converged_skips=2(already_open:2)' in line for line in emitted)
    assert any('sync_business_skips=0(none)' in line for line in emitted)
    assert any('sync_top_skip=already_open:2' in line for line in emitted)


def test_run_emits_latest_refactor_sync_snapshot_when_report_present(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    emitted = []

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        if label == module.DISCOVER_SKILL_OPPORTUNITIES_LABEL:
            _write_opportunity_report(tmp_path)
        if label == module.SYNC_SKILL_TASKS_LABEL:
            _write_sync_report(tmp_path, skip_reasons={'already_open': 1}, skipped_opportunities=1)
        if label == 'Tune refactor sync policy':
            _write_sync_report(
                tmp_path,
                report_relative_path=module.REFACTOR_OPPORTUNITY_TASKS_JSON,
                apply=False,
                apply_mode='full',
                planned_actions=2,
                refresh_planned=0,
                skipped_opportunities=18,
                skip_reasons={
                    'destructive_create_limited': 15,
                    'already_open': 1,
                    'below_score_threshold': 2,
                },
                actions=[
                    {'status': 'planned'},
                    {'status': 'planned'},
                ],
            )
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(profile='unattended', fail_fast=False)
    )

    assert exit_code == 0
    assert any(
        'Refactor sync snapshot: report=fresh, generated_at=' in line
        and 'age_minutes=' in line
        and 'provider=control_plane, mode=dry-run/full, planned=2, refreshed=0, preview_actions=2, skipped=18, capacity_skips=15(destructive_create_limited:15), converged_skips=1(already_open:1), business_skips=2(below_score_threshold:2), top_skip=destructive_create_limited:15'
        in line
        for line in emitted
    )
    assert any('refactor_report=fresh' in line for line in emitted)
    assert any('refactor_age_minutes=' in line for line in emitted)
    assert any('refactor_planned=2' in line for line in emitted)
    assert any('refactor_refreshed=0' in line for line in emitted)
    assert any('refactor_preview_actions=2' in line for line in emitted)
    assert any(
        'refactor_capacity_skips=15(destructive_create_limited:15)' in line for line in emitted
    )
    assert any('refactor_converged_skips=1(already_open:1)' in line for line in emitted)
    assert any('refactor_business_skips=2(below_score_threshold:2)' in line for line in emitted)
    assert any('refactor_top_skip=destructive_create_limited:15' in line for line in emitted)


def test_run_marks_latest_refactor_sync_snapshot_stale_when_old(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    emitted = []

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        if label == module.DISCOVER_SKILL_OPPORTUNITIES_LABEL:
            _write_opportunity_report(tmp_path)
        if label == module.SYNC_SKILL_TASKS_LABEL:
            _write_sync_report(tmp_path)
        if label == 'Tune refactor sync policy':
            _write_sync_report(
                tmp_path,
                report_relative_path=module.REFACTOR_OPPORTUNITY_TASKS_JSON,
                generated_at='2000-01-01T00:00:00Z',
                apply=False,
                apply_mode='full',
                planned_actions=1,
                skipped_opportunities=3,
                skip_reasons={'destructive_create_limited': 3},
                actions=[{'status': 'planned'}],
            )
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(profile='unattended', fail_fast=False)
    )

    assert exit_code == 0
    assert any(
        'Refactor sync snapshot: report=stale, generated_at=2000-01-01T00:00:00Z, age_minutes='
        in line
        for line in emitted
    )
    assert any('refactor_report=stale' in line for line in emitted)


def test_run_emits_missing_refactor_sync_snapshot_when_report_absent(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    emitted = []

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        if label == module.DISCOVER_SKILL_OPPORTUNITIES_LABEL:
            _write_opportunity_report(tmp_path)
        if label == module.SYNC_SKILL_TASKS_LABEL:
            _write_sync_report(tmp_path)
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(profile='unattended', fail_fast=False)
    )

    assert exit_code == 0
    assert any('Refactor sync snapshot: report=missing, path=' in line for line in emitted)
    assert any('refactor_report=missing' in line for line in emitted)
    assert any('refactor_generated_at=none' in line for line in emitted)
    assert any('refactor_age_minutes=none' in line for line in emitted)


def test_run_marks_failure_when_discovery_report_is_stale(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    stale_report = _write_opportunity_report(
        tmp_path,
        generated_at='2000-01-01T00:00:00Z',
    )
    stale_ts = (datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()
    os.utime(stale_report, (stale_ts, stale_ts))
    calls = []
    emitted = []

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        calls.append((label, list(command), cwd))
        if label == module.SYNC_SKILL_TASKS_LABEL:
            _write_sync_report(tmp_path)
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(profile='unattended', fail_fast=False)
    )

    assert exit_code == 1
    assert [item[0] for item in calls] == [
        'Tune skill opportunity weights',
        module.DISCOVER_SKILL_OPPORTUNITIES_LABEL,
        'Tune skill sync policy',
        'Tune refactor opportunity weights',
        'Tune refactor sync policy',
        module.SYNC_SKILL_TASKS_LABEL,
    ]
    assert any('discovery report check failed: status=stale' in line for line in emitted)
    assert any('failed=1' in line for line in emitted)
    assert any('discovery_report=stale' in line for line in emitted)


def test_run_emits_degraded_discovery_health_without_failing(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    emitted = []

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        if label == module.DISCOVER_SKILL_OPPORTUNITIES_LABEL:
            _write_opportunity_report(
                tmp_path,
                status='no_recent_signals',
                degraded_inputs=['events_log', 'tests_summary'],
            )
        if label == module.SYNC_SKILL_TASKS_LABEL:
            _write_sync_report(tmp_path)
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(profile='unattended', fail_fast=False)
    )

    assert exit_code == 0
    assert any(
        'Opportunity discovery health degraded: status=no_recent_signals, inputs=events_log, tests_summary'
        in line
        for line in emitted
    )
    assert any('discovery_report=fresh' in line for line in emitted)
    assert any('discovery_inputs=degraded' in line for line in emitted)
    assert any('discovery_status=no_recent_signals' in line for line in emitted)
    assert any('sync_report=fresh' in line for line in emitted)


def test_run_emits_warning_discovery_health_without_failing(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    emitted = []

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        if label == module.DISCOVER_SKILL_OPPORTUNITIES_LABEL:
            _write_opportunity_report(
                tmp_path,
                status='opportunities_found',
                degraded_inputs=['assumptions_root', 'coverage_xml', 'tests_summary'],
                input_status_overrides={'assumptions_root': 'empty'},
            )
        if label == module.SYNC_SKILL_TASKS_LABEL:
            _write_sync_report(tmp_path)
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(profile='unattended', fail_fast=False)
    )

    assert exit_code == 0
    assert any(
        'Opportunity discovery health warning: status=opportunities_found, inputs=tests_summary, coverage_xml'
        in line
        for line in emitted
    )
    assert any('discovery_report=fresh' in line for line in emitted)
    assert any('discovery_inputs=warning' in line for line in emitted)
    assert any('discovery_status=opportunities_found' in line for line in emitted)
    assert any('sync_report=fresh' in line for line in emitted)


def test_run_downgrades_advisory_only_discovery_health_to_healthy(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    emitted = []

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        if label == module.DISCOVER_SKILL_OPPORTUNITIES_LABEL:
            _write_opportunity_report(
                tmp_path,
                status='opportunities_found',
                degraded_inputs=['assumptions_root'],
                input_status_overrides={'assumptions_root': 'empty'},
            )
        if label == module.SYNC_SKILL_TASKS_LABEL:
            _write_sync_report(tmp_path)
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(profile='unattended', fail_fast=False)
    )

    assert exit_code == 0
    assert not any('Opportunity discovery health ' in line for line in emitted)
    assert any('discovery_report=fresh' in line for line in emitted)
    assert any('discovery_inputs=healthy' in line for line in emitted)
    assert any('discovery_status=opportunities_found' in line for line in emitted)


def test_run_marks_failure_when_sync_report_is_stale(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    _write_opportunity_report(tmp_path)
    stale_report = _write_sync_report(tmp_path, generated_at='2000-01-01T00:00:00Z')
    stale_ts = (datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()
    os.utime(stale_report, (stale_ts, stale_ts))
    calls = []
    emitted = []

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        calls.append((label, list(command), cwd))
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(profile='unattended', fail_fast=False)
    )

    assert exit_code == 1
    assert [item[0] for item in calls] == [
        'Tune skill opportunity weights',
        module.DISCOVER_SKILL_OPPORTUNITIES_LABEL,
        'Tune skill sync policy',
        'Tune refactor opportunity weights',
        'Tune refactor sync policy',
        module.SYNC_SKILL_TASKS_LABEL,
    ]
    assert any('sync report check failed: status=stale' in line for line in emitted)
    assert any('failed=1' in line for line in emitted)
    assert any('sync_report=stale' in line for line in emitted)


def test_run_refreshes_sync_report_generated_at(monkeypatch, tmp_path):
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    _write_opportunity_report(tmp_path)
    previous_generated_at = '2000-01-01T00:00:00Z'
    stale_report = _write_sync_report(tmp_path, generated_at=previous_generated_at)
    stale_ts = (datetime.now(timezone.utc) - timedelta(hours=1)).timestamp()
    os.utime(stale_report, (stale_ts, stale_ts))
    emitted = []

    def _fake_run(label, command, *, cwd):  # noqa: ANN001
        if label == module.SYNC_SKILL_TASKS_LABEL:
            _write_sync_report(tmp_path)
        return 0

    monkeypatch.setattr(module, 'run_labeled_command', _fake_run)
    monkeypatch.setattr(module, 'emit_line', emitted.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(profile='unattended', fail_fast=False)
    )

    payload = json.loads(stale_report.read_text(encoding='utf-8'))
    refreshed = module.parse_utc_timestamp(str(payload.get('generated_at') or ''))
    previous = module.parse_utc_timestamp(previous_generated_at)

    assert exit_code == 0
    assert refreshed is not None
    assert previous is not None
    assert refreshed > previous
    assert any('sync_report=fresh' in line for line in emitted)
