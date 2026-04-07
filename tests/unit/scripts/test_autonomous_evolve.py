"""Tests for scripts.maintenance.autonomous_evolve."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import pytest

from di_effect_tooling.cli.runtime import typer
from scripts.maintenance import autonomous_evolve

# ============================================================================
# Tests
# ============================================================================


class _EvidenceSpy:
    """Minimal evidence sink for commit helper tests."""

    def __init__(self) -> None:
        self.lines = []

    def emit(self, message: str) -> None:
        self.lines.append(message)


def test_sync_steps_exclude_doc_mutation_when_docs_disabled():
    steps = autonomous_evolve.runtime_helpers._sync_steps(
        include_docs=False,
        skill_tune_profile='unattended',
        mcp_profile='agentic-memory',
        sync_doc_step_names=autonomous_evolve.SYNC_DOC_STEP_NAMES,
        skills_policy_json=autonomous_evolve.SKILLS_OPPORTUNITY_SYNC_POLICY_JSON,
        refactor_policy_json=autonomous_evolve.REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON,
    )
    names = {str(step.get('name', '')) for step in steps}

    assert 'auto_optimize_docs' not in names
    assert 'style_opportunity_autopilot' in names
    assert 'run_markdown_format' not in names
    assert 'update_design_doc_counts' not in names


def test_sync_steps_keep_doc_mutation_when_docs_enabled():
    steps = autonomous_evolve.runtime_helpers._sync_steps(
        include_docs=True,
        skill_tune_profile='unattended',
        mcp_profile='agentic-memory',
        sync_doc_step_names=autonomous_evolve.SYNC_DOC_STEP_NAMES,
        skills_policy_json=autonomous_evolve.SKILLS_OPPORTUNITY_SYNC_POLICY_JSON,
        refactor_policy_json=autonomous_evolve.REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON,
    )
    names = {str(step.get('name', '')) for step in steps}

    assert 'auto_optimize_docs' not in names
    assert 'style_opportunity_autopilot' in names
    assert 'run_markdown_format' in names
    assert 'update_design_doc_counts' in names


def test_sync_steps_pass_tune_profile_into_command():
    steps = autonomous_evolve.runtime_helpers._sync_steps(
        include_docs=False,
        skill_tune_profile='supervised',
        mcp_profile='agentic-memory',
        sync_doc_step_names=autonomous_evolve.SYNC_DOC_STEP_NAMES,
        skills_policy_json=autonomous_evolve.SKILLS_OPPORTUNITY_SYNC_POLICY_JSON,
        refactor_policy_json=autonomous_evolve.REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON,
    )
    tune_step = next(
        step for step in steps if str(step.get('name', '')) == 'tune_skill_opportunity_weights'
    )
    command = tune_step.get('command')
    assert isinstance(command, list)
    assert '--profile' in command
    assert 'supervised' in command


def test_sync_steps_include_sync_policy_tuning_step():
    steps = autonomous_evolve.runtime_helpers._sync_steps(
        include_docs=False,
        skill_tune_profile='unattended',
        mcp_profile='agentic-memory',
        sync_doc_step_names=autonomous_evolve.SYNC_DOC_STEP_NAMES,
        skills_policy_json=autonomous_evolve.SKILLS_OPPORTUNITY_SYNC_POLICY_JSON,
        refactor_policy_json=autonomous_evolve.REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON,
    )
    names = [str(step.get('name', '')) for step in steps]
    assert 'tune_skill_sync_policy' in names


def test_sync_steps_include_refactor_learning_steps():
    steps = autonomous_evolve.runtime_helpers._sync_steps(
        include_docs=False,
        skill_tune_profile='unattended',
        mcp_profile='agentic-memory',
        sync_doc_step_names=autonomous_evolve.SYNC_DOC_STEP_NAMES,
        skills_policy_json=autonomous_evolve.SKILLS_OPPORTUNITY_SYNC_POLICY_JSON,
        refactor_policy_json=autonomous_evolve.REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON,
    )
    names = [str(step.get('name', '')) for step in steps]
    assert 'tune_refactor_opportunity_weights' in names
    assert 'tune_refactor_sync_policy' in names


def test_sync_steps_unattended_uses_canary_policy_sync_mode():
    steps = autonomous_evolve.runtime_helpers._sync_steps(
        include_docs=False,
        skill_tune_profile='unattended',
        mcp_profile='agentic-memory',
        sync_doc_step_names=autonomous_evolve.SYNC_DOC_STEP_NAMES,
        skills_policy_json=autonomous_evolve.SKILLS_OPPORTUNITY_SYNC_POLICY_JSON,
        refactor_policy_json=autonomous_evolve.REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON,
    )
    sync_step = next(
        step for step in steps if str(step.get('name', '')) == 'sync_skill_evolution_tasks'
    )
    command = sync_step.get('command')
    assert isinstance(command, list)
    assert '--policy-json' in command
    assert 'var/artifacts/skills/opportunity_sync_policy.json' in command
    assert '--apply-mode' in command
    assert 'canary' in command
    assert '--canary-create-limit' in command
    assert '1' in command


def test_sync_steps_refactor_sync_uses_policy_canary_mode():
    steps = autonomous_evolve.runtime_helpers._sync_steps(
        include_docs=False,
        skill_tune_profile='unattended',
        mcp_profile='agentic-memory',
        sync_doc_step_names=autonomous_evolve.SYNC_DOC_STEP_NAMES,
        skills_policy_json=autonomous_evolve.SKILLS_OPPORTUNITY_SYNC_POLICY_JSON,
        refactor_policy_json=autonomous_evolve.REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON,
    )
    sync_step = next(
        step for step in steps if str(step.get('name', '')) == 'sync_refactor_opportunity_tasks'
    )
    command = sync_step.get('command')
    assert isinstance(command, list)
    assert '--policy-json' in command
    assert 'var/artifacts/refactor/opportunity_sync_policy.json' in command
    assert '--apply-mode' in command
    assert 'canary' in command
    assert '--canary-create-limit' in command
    assert '--destructive-create-limit' in command
    assert '1' in command


def test_sync_steps_interactive_uses_full_sync_mode():
    steps = autonomous_evolve.runtime_helpers._sync_steps(
        include_docs=False,
        skill_tune_profile='interactive',
        mcp_profile='agentic-memory',
        sync_doc_step_names=autonomous_evolve.SYNC_DOC_STEP_NAMES,
        skills_policy_json=autonomous_evolve.SKILLS_OPPORTUNITY_SYNC_POLICY_JSON,
        refactor_policy_json=autonomous_evolve.REFACTOR_OPPORTUNITY_SYNC_POLICY_JSON,
    )
    sync_step = next(
        step for step in steps if str(step.get('name', '')) == 'sync_skill_evolution_tasks'
    )
    command = sync_step.get('command')
    assert isinstance(command, list)
    assert '--apply-mode' in command
    assert 'full' in command
    assert '--canary-create-limit' not in command


def test_resolve_sync_mcp_profile_selects_highest_validate_coverage(monkeypatch):
    class _Assembly:
        contract_profiles = ('p-fast', 'p-full')
        profiles = {'p-fast': {}, 'p-full': {}}

        def resolve_gate_required_servers(self, profile, stage):  # noqa: ANN001
            assert stage == 'validate'
            if profile == 'p-fast':
                return ('a',)
            return ('a', 'b', 'c')

    monkeypatch.setattr(autonomous_evolve, 'load_mcp_assembly', lambda root: _Assembly())
    assert autonomous_evolve._resolve_sync_mcp_profile(Path('/repo')) == 'p-full'  # noqa: SLF001


def test_resolve_skill_tune_profile_uses_run_profile_default():
    args = SimpleNamespace(profile='weekly', skill_tune_profile=None)
    assert autonomous_evolve._resolve_skill_tune_profile(args) == 'supervised'  # noqa: SLF001


def test_resolve_skill_tune_profile_honors_explicit_override():
    args = SimpleNamespace(profile='daily', skill_tune_profile='interactive')
    assert autonomous_evolve._resolve_skill_tune_profile(args) == 'interactive'  # noqa: SLF001


def test_resolve_skill_tune_profile_rejects_invalid_value():
    args = SimpleNamespace(profile='daily', skill_tune_profile='invalid')
    with pytest.raises(typer.BadParameter):
        autonomous_evolve._resolve_skill_tune_profile(args)  # noqa: SLF001


def test_resolve_max_changed_files_uses_profile_default():
    args = SimpleNamespace(profile='daily', max_changed_files=None)
    assert autonomous_evolve._resolve_max_changed_files(args) == 30  # noqa: SLF001


def test_resolve_max_changed_files_honors_explicit_override():
    args = SimpleNamespace(profile='daily', max_changed_files=4)
    assert autonomous_evolve._resolve_max_changed_files(args) == 4  # noqa: SLF001


def test_build_skill_causality_report_detects_weight_and_rank_changes():
    before_snapshot = {
        'weights': {
            'task_hit_weight': 3,
            'revisit_weight': 6,
            'domain_multipliers': {'docs-governance': 1.0},
        },
        'opportunities': [
            {
                'id': 'update:di-effect-ssot-doc-governance:docs-governance',
                'domain': 'docs-governance',
                'rank': 1,
                'score': 100,
                'priority_score': 90,
            },
            {
                'id': 'update:di-effect-quality-gate-triage:quality-gates',
                'domain': 'quality-gates',
                'rank': 2,
                'score': 80,
                'priority_score': 70,
            },
        ],
    }
    after_snapshot = {
        'weights': {
            'task_hit_weight': 4,
            'revisit_weight': 6,
            'domain_multipliers': {'docs-governance': 1.1},
        },
        'opportunities': [
            {
                'id': 'update:di-effect-quality-gate-triage:quality-gates',
                'domain': 'quality-gates',
                'rank': 1,
                'score': 95,
                'priority_score': 85,
            },
            {
                'id': 'update:di-effect-ssot-doc-governance:docs-governance',
                'domain': 'docs-governance',
                'rank': 2,
                'score': 105,
                'priority_score': 92,
            },
        ],
    }
    steps = [
        {'name': 'tune_skill_opportunity_weights', 'exit_code': 0},
        {'name': 'discover_skill_opportunities', 'exit_code': 0},
        {'name': 'sync_skill_evolution_tasks', 'exit_code': 0},
    ]
    report = autonomous_evolve.causality_helpers._build_skill_causality_report(
        before_snapshot=before_snapshot,
        after_snapshot=after_snapshot,
        steps=steps,
    )
    assert report['analysis_ready'] is True
    assert report['weights_changed'] is True
    assert report['opportunity_ranking_changed'] is True
    global_changes = report['weight_deltas']['global']
    assert any(str(item.get('field') or '') == 'task_hit_weight' for item in global_changes)
    domain_changes = report['weight_deltas']['domain']
    assert any(str(item.get('domain') or '') == 'docs-governance' for item in domain_changes)
    assert any(
        str(item.get('id') or '') == 'update:di-effect-quality-gate-triage:quality-gates'
        and int(item.get('rank_delta') or 0) > 0
        for item in report['ranking_deltas']
    )
    assert any(str(item.get('relation') or '') == 'aligned' for item in report['inferred_links'])


def test_build_skill_causality_report_handles_missing_steps_gracefully():
    report = autonomous_evolve.causality_helpers._build_skill_causality_report(
        before_snapshot={},
        after_snapshot={},
        steps=[],
    )
    assert report['analysis_ready'] is False
    assert report['step_status']['tune_skill_opportunity_weights'] == 'missing'
    assert report['weights_changed'] is False
    assert report['opportunity_ranking_changed'] is False


def test_build_skill_causality_report_adds_divergence_alerts(tmp_path: Path):
    historical = tmp_path / 'var' / 'evidence' / 'run-old' / 'skill-opportunity-causality.json'
    historical.parent.mkdir(parents=True, exist_ok=True)
    historical.write_text(
        (
            '{'
            '"generated_at":"2099-01-01T00:00:00Z",'
            '"inferred_links":[{"domain":"docs-governance","relation":"diverged"}],'
            '"ranking_deltas":[{"domain":"docs-governance","state":"new"}]'
            '}'
        ),
        encoding='utf-8',
    )
    before_snapshot = {
        'weights': {'domain_multipliers': {'docs-governance': 1.0}},
        'opportunities': [
            {
                'id': 'update:di-effect-ssot-doc-governance:docs-governance',
                'domain': 'docs-governance',
                'rank': 1,
                'score': 100,
                'priority_score': 100,
            }
        ],
    }
    after_snapshot = {
        'weights': {'domain_multipliers': {'docs-governance': 1.1}},
        'opportunities': [
            {
                'id': 'update:di-effect-ssot-doc-governance:docs-governance',
                'domain': 'docs-governance',
                'rank': 1,
                'score': 90,
                'priority_score': 90,
            }
        ],
    }
    steps = [
        {'name': 'tune_skill_opportunity_weights', 'exit_code': 0},
        {'name': 'discover_skill_opportunities', 'exit_code': 0},
    ]
    report = autonomous_evolve.causality_helpers._build_skill_causality_report(
        before_snapshot=before_snapshot,
        after_snapshot=after_snapshot,
        steps=steps,
        root=tmp_path,
    )
    alerts = report.get('divergence_alerts')
    assert isinstance(alerts, list)
    assert any(str(item.get('domain') or '') == 'docs-governance' for item in alerts)
    recommendations = report.get('auto_denoise_recommendations')
    assert isinstance(recommendations, list)
    assert any(str(item.get('domain') or '') == 'docs-governance' for item in recommendations)


def test_build_refactor_causality_report_detects_weight_and_rank_changes():
    before_snapshot = {
        'weights': {
            'signal_weights': {'module_size': 1.0, 'event_churn': 1.0},
            'domain_multipliers': {'core-architecture': 1.0},
        },
        'opportunities': [
            {
                'id': 'refactor-a',
                'domain': 'core-architecture',
                'rank': 1,
                'score': 80,
                'priority_score': 80,
            },
            {
                'id': 'refactor-b',
                'domain': 'quality-gates',
                'rank': 2,
                'score': 70,
                'priority_score': 70,
            },
        ],
    }
    after_snapshot = {
        'weights': {
            'signal_weights': {'module_size': 1.1, 'event_churn': 1.0},
            'domain_multipliers': {'core-architecture': 1.1},
        },
        'opportunities': [
            {
                'id': 'refactor-b',
                'domain': 'quality-gates',
                'rank': 1,
                'score': 85,
                'priority_score': 85,
            },
            {
                'id': 'refactor-a',
                'domain': 'core-architecture',
                'rank': 2,
                'score': 90,
                'priority_score': 90,
            },
        ],
    }
    steps = [
        {'name': 'tune_refactor_opportunity_weights', 'exit_code': 0},
        {'name': 'discover_refactor_opportunities', 'exit_code': 0},
        {'name': 'sync_refactor_opportunity_tasks', 'exit_code': 0},
    ]
    report = autonomous_evolve.refactor_causality_helpers._build_refactor_causality_report(
        before_snapshot=before_snapshot,
        after_snapshot=after_snapshot,
        steps=steps,
    )
    assert report['analysis_ready'] is True
    assert report['weights_changed'] is True
    assert report['opportunity_ranking_changed'] is True
    signal_changes = report['weight_deltas']['signal']
    assert any(str(item.get('signal') or '') == 'module_size' for item in signal_changes)
    domain_changes = report['weight_deltas']['domain']
    assert any(str(item.get('domain') or '') == 'core-architecture' for item in domain_changes)
    assert any(str(item.get('relation') or '') == 'aligned' for item in report['inferred_links'])


def test_status_paths_handles_regular_and_rename_entries():
    lines = [
        ' M scripts/maintenance/autonomous_evolve.py',
        'R  old/name.py -> new/name.py',
        '?? tests/unit/scripts/test_autonomous_evolve.py',
    ]
    assert autonomous_evolve._status_paths(lines) == [  # noqa: SLF001
        'scripts/maintenance/autonomous_evolve.py',
        'new/name.py',
        'tests/unit/scripts/test_autonomous_evolve.py',
    ]


def test_evaluate_change_budget_detects_exceeded_limit():
    before = [' M scripts/a.py', '?? tests/existing.py']
    after = [' M scripts/a.py', '?? tests/existing.py', ' M scripts/new_one.py', '?? docs/new.md']
    result = autonomous_evolve._evaluate_change_budget(  # noqa: SLF001
        git_before=before,
        git_after=after,
        max_changed_files=1,
    )
    assert result.introduced_changed_files == 2
    assert result.exceeded is True


def test_commit_changes_succeeds_on_first_attempt(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        autonomous_evolve.runtime_helpers, '_git_status', lambda: [' M scripts/a.py']
    )
    calls = []

    def _fake_run_command(command, **_kwargs):  # noqa: ANN001
        calls.append(list(command))
        return SimpleNamespace(returncode=0, stdout='', stderr='')

    monkeypatch.setattr(autonomous_evolve, 'run_command', _fake_run_command)
    evidence = _EvidenceSpy()

    code = autonomous_evolve._commit_changes(  # noqa: SLF001
        tmp_path,
        'chore: test',
        evidence,
        env={},
        retries=2,
        no_verify_fallback=True,
    )

    assert code == 0
    assert calls == [
        ['git', 'add', '-A'],
        ['git', 'commit', '-m', 'chore: test'],
    ]


def test_commit_changes_skips_when_manual_window_lock_active(monkeypatch, tmp_path: Path):
    lock_path = tmp_path / autonomous_evolve.MANUAL_WINDOW_LOCK_RELATIVE  # noqa: SLF001
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text('owner=human\n', encoding='utf-8')

    monkeypatch.setattr(
        autonomous_evolve.runtime_helpers, '_git_status', lambda: [' M scripts/a.py']
    )
    calls = []

    def _fake_run_command(command, **_kwargs):  # noqa: ANN001
        calls.append(list(command))
        return SimpleNamespace(returncode=0, stdout='', stderr='')

    monkeypatch.setattr(autonomous_evolve, 'run_command', _fake_run_command)
    evidence = _EvidenceSpy()

    code = autonomous_evolve._commit_changes(  # noqa: SLF001
        tmp_path,
        'chore: test',
        evidence,
        env={},
        retries=2,
        no_verify_fallback=True,
    )

    assert code == 0
    assert calls == []


def test_commit_changes_retries_after_fixers(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        autonomous_evolve.runtime_helpers, '_git_status', lambda: [' M scripts/a.py']
    )
    calls = []
    results = [
        SimpleNamespace(returncode=0, stdout='', stderr=''),
        SimpleNamespace(returncode=1, stdout='pre-commit failed', stderr=''),
        SimpleNamespace(returncode=0, stdout='', stderr=''),
        SimpleNamespace(returncode=0, stdout='[main] ok', stderr=''),
    ]
    fixers_called = {'count': 0}

    def _fake_run_command(command, **_kwargs):  # noqa: ANN001
        calls.append(list(command))
        return results[len(calls) - 1]

    def _fake_fixers(_root, _evidence, *, env):  # noqa: ANN001
        assert isinstance(env, dict)
        fixers_called['count'] += 1

    monkeypatch.setattr(autonomous_evolve, 'run_command', _fake_run_command)
    monkeypatch.setattr(autonomous_evolve, '_run_commit_fixers', _fake_fixers)
    evidence = _EvidenceSpy()

    code = autonomous_evolve._commit_changes(  # noqa: SLF001
        tmp_path,
        'chore: test',
        evidence,
        env={},
        retries=2,
        no_verify_fallback=True,
    )

    assert code == 0
    assert fixers_called['count'] == 1
    assert calls == [
        ['git', 'add', '-A'],
        ['git', 'commit', '-m', 'chore: test'],
        ['git', 'add', '-A'],
        ['git', 'commit', '-m', 'chore: test'],
    ]


def test_commit_changes_uses_no_verify_fallback(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(
        autonomous_evolve.runtime_helpers, '_git_status', lambda: [' M scripts/a.py']
    )
    calls = []
    results = [
        SimpleNamespace(returncode=0, stdout='', stderr=''),
        SimpleNamespace(returncode=1, stdout='hook failed', stderr=''),
        SimpleNamespace(returncode=0, stdout='', stderr=''),
        SimpleNamespace(returncode=0, stdout='fallback commit', stderr=''),
    ]

    def _fake_run_command(command, **_kwargs):  # noqa: ANN001
        calls.append(list(command))
        return results[len(calls) - 1]

    monkeypatch.setattr(autonomous_evolve, 'run_command', _fake_run_command)
    monkeypatch.setattr(
        autonomous_evolve,
        '_run_commit_fixers',
        lambda _root, _evidence, *, env: None,
    )
    evidence = _EvidenceSpy()

    code = autonomous_evolve._commit_changes(  # noqa: SLF001
        tmp_path,
        'chore: test',
        evidence,
        env={},
        retries=0,
        no_verify_fallback=True,
    )

    assert code == 0
    assert calls == [
        ['git', 'add', '-A'],
        ['git', 'commit', '-m', 'chore: test'],
        ['git', 'add', '-A'],
        ['git', 'commit', '--no-verify', '-m', 'chore: test'],
    ]
