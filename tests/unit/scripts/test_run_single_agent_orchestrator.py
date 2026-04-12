"""Tests for scripts.maintenance.run_single_agent_orchestrator."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path
from types import SimpleNamespace

import pytest

from di_effect_tooling.cli.runtime import typer
from scripts.maintenance import run_single_agent_orchestrator as orchestrator
from tests._json import load_json_mapping_file
from tests._json import write_json_document_file
from tests._toml import write_toml_mapping_text_file

# ============================================================================
# Tests
# ============================================================================


def test_validate_args_rejects_invalid_stage():
    args = SimpleNamespace(profile='daily', stage='invalid', verify_mode='fast')
    with pytest.raises(typer.BadParameter):
        orchestrator._validate_args(args)  # noqa: SLF001


def test_validate_args_rejects_invalid_executor_mode():
    args = SimpleNamespace(
        profile='daily',
        stage='full',
        verify_mode='fast',
        executor_mode='invalid',
    )
    with pytest.raises(typer.BadParameter):
        orchestrator._validate_args(args)  # noqa: SLF001


def test_build_decision_specs_merges_sources(tmp_path: Path):
    refactor_path = tmp_path / 'var' / 'artifacts' / 'refactor' / 'opportunities.json'
    skills_path = tmp_path / 'var' / 'artifacts' / 'skills' / 'opportunities.json'
    refactor_path.parent.mkdir(parents=True, exist_ok=True)
    skills_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        refactor_path,
        {
            'opportunities': [
                {
                    'id': 'ref-1',
                    'score': 42,
                    'domain': 'quality-gates',
                    'goal': 'Split module',
                    'action': 'split-module',
                    'risk_budget': 'medium',
                    'confidence': 'high',
                    'recommended_lane': 'kernel',
                    'signals': ['chronicle_compaction_required'],
                    'details': {
                        'chronicle_compaction_required': {
                            'subject_ids': ['repo.kernel'],
                            'transition_ids': ['transition.commit.repo.kernel'],
                            'reuse_decisions': ['extract'],
                        }
                    },
                    'files': ['scripts/run/run_policy.py'],
                    'acceptance': ['a'],
                }
            ]
        },
        indent=None,
        ensure_ascii=True,
    )
    write_json_document_file(
        skills_path,
        {
            'opportunities': [
                {
                    'id': 'skill-1',
                    'score': 30,
                    'domain': 'skills-platform',
                    'goal': 'Tune skill',
                    'action': 'update-skill',
                    'risk_budget': 'low',
                    'confidence': 'medium',
                    'files': ['skills/x/SKILL.md'],
                    'acceptance': ['b'],
                }
            ]
        },
        indent=None,
        ensure_ascii=True,
    )

    specs, counts = orchestrator._build_decision_specs(  # noqa: SLF001
        root=tmp_path,
        max_decisions=10,
    )
    assert counts == {'refactor': 1, 'skills': 1}
    assert len(specs) == 2
    assert specs[0]['id'] == 'ref-1'
    assert specs[0]['recommended_lane'] == 'kernel'
    assert specs[0]['kernel_compaction_frontload'] is True
    assert specs[0]['compaction_required'] is True
    assert specs[0]['transition_reuse_decisions'] == ['extract']
    assert specs[0]['subject_ids'] == ['repo.kernel']
    assert specs[0]['transition_ids'] == ['transition.commit.repo.kernel']
    assert specs[1]['id'] == 'skill-1'
    assert specs[1]['kernel_compaction_frontload'] is False


def test_role_architect_writes_decision_specs(tmp_path: Path):
    refactor_path = tmp_path / 'var' / 'artifacts' / 'refactor' / 'opportunities.json'
    refactor_path.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        refactor_path,
        {'opportunities': [{'id': 'ref-1', 'score': 11}]},
        indent=None,
        ensure_ascii=True,
    )
    context = {
        'root': tmp_path,
        'max_decisions': 5,
        'decision_specs_path': tmp_path / 'var' / 'artifacts' / 'autonomy' / 'decision_specs.json',
    }
    result = orchestrator._role_architect(context)  # noqa: SLF001
    assert result['exit_code'] == 0
    payload = load_json_mapping_file(context['decision_specs_path'])
    assert payload['items'][0]['id'] == 'ref-1'


def test_role_scout_runs_graph_and_abstraction_steps(monkeypatch, tmp_path: Path):
    captured = {'commands': []}

    def _fake_run_commands(*, root: Path, commands, dry_run: bool):  # noqa: ANN001
        assert root == tmp_path
        assert dry_run
        captured['commands'] = [list(command) for command in commands]
        return [
            {
                'command': list(command),
                'exit_code': 0,
                'stdout': '',
                'stderr': '',
                'dry_run': True,
            }
            for command in commands
        ]

    monkeypatch.setattr(orchestrator, '_run_commands', _fake_run_commands)
    result = orchestrator._role_scout({'root': tmp_path, 'dry_run': True})  # noqa: SLF001
    assert result['status'] == 'ok'
    commands = [' '.join(command) for command in captured['commands']]
    assert any('scripts.maintenance.build_repo_graph_index' in command for command in commands)
    assert any(
        'scripts.maintenance.generate_abstraction_recommendations' in command
        for command in commands
    )


def test_role_scout_reuses_artifacts_when_discovery_disabled(tmp_path: Path):
    result = orchestrator._role_scout(  # noqa: SLF001
        {
            'root': tmp_path,
            'dry_run': True,
            'enable_opportunity_discovery': False,
        }
    )
    assert result['status'] == 'ok'
    assert result['mode'] == 'artifacts_reuse'
    assert result['commands'] == []


def test_build_executor_command_scheduled_skips_heavy_stages():
    command = orchestrator._build_executor_command(  # noqa: SLF001
        {
            'profile': 'daily',
            'executor_mode': 'scheduled',
            'commit': False,
            'commit_message': 'x',
            'commit_retries': 0,
            'commit_no_verify_fallback': True,
        }
    )
    joined = ' '.join(command)
    assert '--executor-mode' not in joined
    assert '--skip-sync' in command
    assert '--skip-maintenance' in command
    assert '--skip-docs' in command
    assert '--skip-policy' in command
    assert '--skip-tests' in command


def test_resolve_roles_scheduled_excludes_curator():
    roles = orchestrator._resolve_roles('full', executor_mode='scheduled')  # noqa: SLF001
    assert roles == ['scout', 'architect', 'executor', 'verifier', 'governor']


def test_resolve_roles_can_disable_scout_and_curator():
    roles = orchestrator._resolve_roles(  # noqa: SLF001
        'full',
        executor_mode='full',
        disable_scout_role=True,
        disable_curator_role=True,
    )
    assert roles == ['architect', 'executor', 'verifier', 'governor']


def test_role_governor_fails_when_budget_exceeded(monkeypatch, tmp_path: Path):
    baseline = ['a.py']
    monkeypatch.setattr(orchestrator, '_git_status_paths', lambda _root: ['a.py', 'b.py', 'c.py'])
    monkeypatch.setattr(orchestrator, '_git_diff_numstat', lambda _root: {})
    monkeypatch.setattr(
        orchestrator,
        'run_command',
        lambda *_args, **_kwargs: SimpleNamespace(returncode=0, stdout='diff', stderr=''),
    )
    context = {
        'root': tmp_path,
        'artifact_root': tmp_path / 'var' / 'artifacts' / 'autonomy',
        'baseline_changed': baseline,
        'baseline_diff_stats': {},
        'decision_specs_path': tmp_path / 'var' / 'artifacts' / 'autonomy' / 'decision_specs.json',
        'max_changed_files': 2,
        'max_added_lines': 1000,
        'max_removed_lines': 1000,
        'require_decision_spec_coverage': False,
        'auto_rollback_on_governor_failure': False,
        'rollback_command_timeout_seconds': 10,
        'dry_run': False,
        'verifier_exit_code': 0,
    }
    result = orchestrator._role_governor(context)  # noqa: SLF001
    assert result['status'] == 'failed'
    assert result['exit_code'] == 3
    assert 'changed_file_budget_exceeded' in result['reasons']
    assert Path(result['rollback_patch']).exists()


def test_role_verifier_runs_diff_validation_before_ci(tmp_path: Path):
    verify_report_path = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'verify_report.json'
    context = {
        'root': tmp_path,
        'verify_report_path': verify_report_path,
        'verify_mode': 'fast',
        'dry_run': True,
    }
    result = orchestrator._role_verifier(context)  # noqa: SLF001
    assert result['exit_code'] == 0
    payload = load_json_mapping_file(verify_report_path)
    commands = payload.get('commands')
    assert isinstance(commands, list)
    assert len(commands) == 2
    first = str(commands[0].get('command', []))
    second = str(commands[1].get('command', []))
    assert 'scripts.maintenance.run_diff_validation' in first
    assert '--tests-workers' not in first
    assert '--tests-fallback' not in first
    assert '--tests-working-tree-scope' not in first
    assert 'scripts.run.run_ci_pipeline' in second
    assert '--skip-policy' in second
    assert '--skip-tests' in second
    assert '--auto-discover-refactor-opportunities' not in second
    assert '--auto-sync-refactor-tasks' not in second
    assert (
        payload.get('diff_validation_report') == orchestrator.diff_validation._DEFAULTS.report_path
    )


def test_role_verifier_scheduled_mode_skips_ci_pipeline(monkeypatch, tmp_path: Path):
    verify_report_path = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'verify_report.json'
    artifact_root = tmp_path / 'var' / 'artifacts' / 'autonomy'
    context = {
        'root': tmp_path,
        'artifact_root': artifact_root,
        'verify_report_path': verify_report_path,
        'verify_mode': 'fast',
        'executor_mode': 'scheduled',
        'baseline_changed': ['a.py'],
        'baseline_diff_stats': {'a.py': {'added': 1, 'removed': 0}},
        'dry_run': True,
    }
    monkeypatch.setattr(orchestrator, '_git_status_paths', lambda _root: ['a.py', 'b.py'])
    monkeypatch.setattr(
        orchestrator,
        '_git_diff_numstat',
        lambda _root: {
            'a.py': {'added': 3, 'removed': 0},
            'b.py': {'added': 2, 'removed': 0},
        },
    )
    result = orchestrator._role_verifier(context)  # noqa: SLF001
    assert result['exit_code'] == 0
    payload = load_json_mapping_file(verify_report_path)
    commands = payload.get('commands')
    assert isinstance(commands, list)
    assert len(commands) == 1
    first = str(commands[0].get('command', []))
    assert 'scripts.maintenance.run_diff_validation' in first
    assert '--tests-changed-files-manifest' in first
    assert payload.get('tests_changed_files_count') == 2
    manifest_path = Path(payload.get('tests_changed_files_manifest'))
    assert manifest_path.exists()
    assert manifest_path.read_text(encoding='utf-8').splitlines() == ['a.py', 'b.py']
    assert payload.get('ci_pipeline_skipped') is True


def test_collect_cycle_delta_paths_includes_incremental_changes():
    delta = orchestrator._collect_cycle_delta_paths(  # noqa: SLF001
        baseline_changed=['docs/a.md', 'scripts/x.py'],
        baseline_diff_stats={'docs/a.md': {'added': 10, 'removed': 1}},
        current_changed=['docs/a.md', 'scripts/x.py', 'packages/di-effect-tooling/src/a.py'],
        current_diff_stats={
            'docs/a.md': {'added': 10, 'removed': 1},
            'scripts/x.py': {'added': 5, 'removed': 0},
            'packages/di-effect-tooling/src/a.py': {'added': 2, 'removed': 0},
        },
    )
    assert delta == ['packages/di-effect-tooling/src/a.py', 'scripts/x.py']


def test_role_curator_uses_shared_learning_bundle_and_memory_maintenance(
    monkeypatch, tmp_path: Path
):
    (tmp_path / orchestrator.SKILLS_OPPORTUNITIES_JSON).parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        tmp_path / orchestrator.SKILLS_OPPORTUNITIES_JSON,
        {
            'generated_at': '2026-03-31T04:30:00Z',
            'diagnostics': {
                'status': 'no_recent_signals',
                'message': 'missing upstream inputs',
                'selected_domain_count': 0,
                'input_health': {
                    'chronicle': {'status': 'missing'},
                    'assumptions_root': {'status': 'recent'},
                    'tests_summary': {'status': 'recent'},
                    'coverage_xml': {'status': 'recent'},
                    'sync_task_report': {'status': 'recent'},
                },
            },
            'opportunities': [],
        },
        indent=None,
        ensure_ascii=True,
    )
    captured = {'commands': []}

    def _fake_run_commands(*, root: Path, commands, dry_run: bool):  # noqa: ANN001
        assert root == tmp_path
        assert dry_run
        captured['commands'] = [list(command) for command in commands]
        return [
            {
                'command': list(command),
                'exit_code': 0,
                'stdout': '',
                'stderr': '',
                'dry_run': True,
            }
            for command in commands
        ]

    monkeypatch.setattr(orchestrator, '_run_commands', _fake_run_commands)
    result = orchestrator._role_curator({'root': tmp_path, 'dry_run': True})  # noqa: SLF001
    assert result['status'] == 'ok'
    assert result['skill_discovery']['status'] == 'no_recent_signals'
    assert result['skill_discovery']['inputs_status'] == 'degraded'
    assert result['skill_discovery']['degraded_inputs'] == ['chronicle']
    commands = [' '.join(command) for command in captured['commands']]
    assert any(
        'scripts.maintenance.run_opportunity_learning_tune' in command for command in commands
    )
    assert any('--profile unattended --keep-going' in command for command in commands)
    assert any('scripts.maintenance.maintain_autonomy_memory' in command for command in commands)


def test_run_cycle_emits_skill_discovery_in_terminal_summary(monkeypatch, tmp_path: Path):
    emitted = []
    monkeypatch.setattr(orchestrator, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(orchestrator, '_git_status_paths', lambda _root: [])
    monkeypatch.setattr(orchestrator, '_git_diff_numstat', lambda _root: {})
    monkeypatch.setattr(
        orchestrator.learning_tune_bundle,
        'load_skill_discovery_health',
        lambda *, root: {
            'status': 'no_recent_signals',
            'inputs_status': 'degraded',
            'degraded_inputs': ['chronicle'],
        },
    )
    monkeypatch.setattr(
        orchestrator,
        '_ROLE_HANDLERS',
        {
            'curator': lambda _ctx: {
                'role': 'curator',
                'status': 'ok',
                'exit_code': 0,
                'skill_discovery': {
                    'status': 'no_recent_signals',
                    'inputs_status': 'degraded',
                },
            }
        },
    )
    monkeypatch.setattr(orchestrator, 'emit_line', emitted.append)
    args = SimpleNamespace(
        profile='daily',
        stage='curator',
        verify_mode='fast',
        artifact_root='var/artifacts/autonomy',
        decision_specs_path='var/artifacts/autonomy/decision_specs.json',
        verify_report_path='var/artifacts/autonomy/verify_report.json',
        cycle_report_path='var/artifacts/autonomy/latest_cycle_summary.json',
        events_log_path='var/artifacts/autonomy/events_summary.jsonl',
        memory_db_path='var/tools/autonomy/memory/autonomy_memory_summary.sqlite',
        memory_log_path='var/artifacts/autonomy/memory_log_summary.jsonl',
        max_decisions=10,
        max_changed_files=20,
        max_added_lines=1000,
        max_removed_lines=1000,
        failure_budget=2,
        require_decision_spec_coverage=False,
        auto_rollback_on_governor_failure=False,
        rollback_command_timeout_seconds=10,
        continue_on_failure=True,
        commit=False,
        commit_message='x',
        commit_retries=0,
        commit_no_verify_fallback=True,
        dry_run=True,
        executor_mode='full',
        disable_scout_role=False,
        disable_curator_role=False,
        enable_opportunity_discovery=True,
    )

    code = orchestrator._run_cycle(args)  # noqa: SLF001

    assert code == 0
    assert any(
        'Role curator: status=ok exit_code=0 duration=' in line
        and 'skill_discovery=no_recent_signals/degraded' in line
        for line in emitted
    )
    assert any(
        'Single-agent cycle report:' in line
        and 'skill_discovery=no_recent_signals/degraded' in line
        for line in emitted
    )


def test_run_cycle_emits_reports(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(orchestrator, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(orchestrator, '_git_status_paths', lambda _root: [])
    (tmp_path / orchestrator.SKILLS_OPPORTUNITIES_JSON).parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        tmp_path / orchestrator.SKILLS_OPPORTUNITIES_JSON,
        {
            'generated_at': '2026-03-31T04:31:00Z',
            'diagnostics': {
                'status': 'opportunities_found',
                'message': 'ranked opportunities available',
                'selected_domain_count': 2,
                'input_health': {
                    'chronicle': {'status': 'recent'},
                    'assumptions_root': {'status': 'recent'},
                    'tests_summary': {'status': 'recent'},
                    'coverage_xml': {'status': 'recent'},
                    'sync_task_report': {'status': 'recent'},
                },
            },
            'opportunities': [{'id': 'skill-1'}, {'id': 'skill-2'}],
        },
        indent=None,
        ensure_ascii=True,
    )
    monkeypatch.setattr(
        orchestrator,
        '_ROLE_HANDLERS',
        {
            'scout': lambda _ctx: {'role': 'scout', 'status': 'ok', 'exit_code': 0},
            'architect': lambda _ctx: {'role': 'architect', 'status': 'ok', 'exit_code': 0},
            'executor': lambda _ctx: {'role': 'executor', 'status': 'ok', 'exit_code': 0},
            'verifier': lambda _ctx: {'role': 'verifier', 'status': 'ok', 'exit_code': 0},
            'governor': lambda _ctx: {'role': 'governor', 'status': 'ok', 'exit_code': 0},
            'curator': lambda _ctx: {'role': 'curator', 'status': 'ok', 'exit_code': 0},
        },
    )
    args = SimpleNamespace(
        profile='daily',
        stage='full',
        verify_mode='fast',
        artifact_root='var/artifacts/autonomy',
        decision_specs_path='var/artifacts/autonomy/decision_specs.json',
        verify_report_path='var/artifacts/autonomy/verify_report.json',
        cycle_report_path='var/artifacts/autonomy/latest_cycle.json',
        events_log_path='var/artifacts/autonomy/events.jsonl',
        memory_db_path='var/tools/autonomy/memory/autonomy_memory.sqlite',
        memory_log_path='var/artifacts/autonomy/memory_log.jsonl',
        max_decisions=10,
        max_changed_files=20,
        max_added_lines=1000,
        max_removed_lines=1000,
        failure_budget=2,
        require_decision_spec_coverage=False,
        auto_rollback_on_governor_failure=False,
        rollback_command_timeout_seconds=10,
        continue_on_failure=True,
        commit=False,
        commit_message='x',
        commit_retries=0,
        commit_no_verify_fallback=True,
        dry_run=True,
    )
    code = orchestrator._run_cycle(args)  # noqa: SLF001
    assert code == 0
    cycle_path = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'latest_cycle.json'
    assert cycle_path.exists()
    assert (tmp_path / 'var' / 'artifacts' / 'autonomy' / 'events.jsonl').exists()
    assert (tmp_path / 'var' / 'tools' / 'autonomy' / 'memory' / 'autonomy_memory.sqlite').exists()
    payload = load_json_mapping_file(cycle_path)
    skill_discovery = payload['summary']['skill_discovery']
    assert skill_discovery['status'] == 'opportunities_found'
    assert skill_discovery['inputs_status'] == 'healthy'
    assert skill_discovery['opportunity_count'] == 2


def test_role_governor_fails_when_decision_spec_coverage_missing(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(orchestrator, '_git_status_paths', lambda _root: ['a.py', 'b.py'])
    monkeypatch.setattr(orchestrator, '_git_diff_numstat', lambda _root: {})
    monkeypatch.setattr(
        orchestrator,
        'run_command',
        lambda *_args, **_kwargs: SimpleNamespace(returncode=0, stdout='diff', stderr=''),
    )
    decision_specs = tmp_path / 'var' / 'artifacts' / 'autonomy' / 'decision_specs.json'
    decision_specs.parent.mkdir(parents=True, exist_ok=True)
    write_json_document_file(
        decision_specs,
        {'items': [{'files': ['c.py']}]},
        indent=None,
        ensure_ascii=True,
    )
    context = {
        'root': tmp_path,
        'artifact_root': tmp_path / 'var' / 'artifacts' / 'autonomy',
        'baseline_changed': ['a.py'],
        'baseline_diff_stats': {},
        'decision_specs_path': decision_specs,
        'max_changed_files': 20,
        'max_added_lines': 1000,
        'max_removed_lines': 1000,
        'require_decision_spec_coverage': True,
        'auto_rollback_on_governor_failure': False,
        'rollback_command_timeout_seconds': 10,
        'dry_run': False,
        'verifier_exit_code': 0,
    }
    result = orchestrator._role_governor(context)  # noqa: SLF001
    assert result['status'] == 'failed'
    assert 'decision_spec_coverage_missing' in result['reasons']


def test_module_defaults_can_load_profile_override(monkeypatch, tmp_path):
    profile_path = tmp_path / 'run_single_agent_orchestrator.toml'
    write_toml_mapping_text_file(
        profile_path,
        '\n'.join(
            [
                '[defaults]',
                'profile = "weekly"',
                'stage = "verifier"',
                'verify_mode = "full"',
                'executor_mode = "scheduled"',
                'artifact_root = "var/artifacts/autonomy/custom_cycle"',
                'decision_specs_path = "var/artifacts/autonomy/custom_cycle/decision_specs.json"',
                'verify_report_path = "var/artifacts/autonomy/custom_cycle/verify_report.json"',
                'cycle_report_path = "var/artifacts/autonomy/custom_cycle/latest_cycle.json"',
                'events_log_path = "var/artifacts/autonomy/custom_cycle/events.jsonl"',
                'memory_db_path = "var/tools/autonomy/custom/autonomy_memory.sqlite"',
                'memory_log_path = "var/artifacts/autonomy/custom_cycle/memory_log.jsonl"',
                'max_decisions = 7',
                'max_changed_files = 15',
                'max_added_lines = 500',
                'max_removed_lines = 400',
                'failure_budget = 1',
                'require_decision_spec_coverage = true',
                'auto_rollback_on_governor_failure = true',
                'rollback_command_timeout_seconds = 45',
                'enable_opportunity_discovery = false',
                'disable_scout_role = true',
                'disable_curator_role = true',
                'continue_on_failure = false',
                'commit = true',
                'commit_message = "chore: custom single-agent cycle"',
                'commit_retries = 3',
                'commit_no_verify_fallback = false',
                'dry_run = true',
            ]
        )
        + '\n',
    )
    monkeypatch.setenv('DI_EFFECT_RUN_SINGLE_AGENT_ORCHESTRATOR_PROFILE_PATH', str(profile_path))
    reloaded = importlib.reload(orchestrator)
    try:
        assert reloaded._DEFAULTS.profile == 'weekly'  # noqa: SLF001
        assert reloaded._DEFAULTS.stage == 'verifier'  # noqa: SLF001
        assert reloaded._DEFAULTS.verify_mode == 'full'  # noqa: SLF001
        assert reloaded._DEFAULTS.executor_mode == 'scheduled'  # noqa: SLF001
        assert reloaded._DEFAULTS.artifact_root == 'var/artifacts/autonomy/custom_cycle'  # noqa: SLF001
        assert reloaded._DEFAULTS.max_decisions == 7  # noqa: SLF001
        assert reloaded._DEFAULTS.failure_budget == 1  # noqa: SLF001
        assert reloaded._DEFAULTS.require_decision_spec_coverage is True  # noqa: SLF001
        assert reloaded._DEFAULTS.enable_opportunity_discovery is False  # noqa: SLF001
        assert reloaded._DEFAULTS.disable_scout_role is True  # noqa: SLF001
        assert reloaded._DEFAULTS.disable_curator_role is True  # noqa: SLF001
        assert reloaded._DEFAULTS.commit is True  # noqa: SLF001
        assert reloaded._DEFAULTS.commit_message == 'chore: custom single-agent cycle'  # noqa: SLF001
        assert reloaded._DEFAULTS.commit_retries == 3  # noqa: SLF001
        assert reloaded._DEFAULTS.commit_no_verify_fallback is False  # noqa: SLF001
        assert reloaded._DEFAULTS.dry_run is True  # noqa: SLF001
    finally:
        monkeypatch.delenv('DI_EFFECT_RUN_SINGLE_AGENT_ORCHESTRATOR_PROFILE_PATH', raising=False)
        importlib.reload(reloaded)
