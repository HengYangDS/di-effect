"""Tests for scripts.run.run_ci_pipeline helpers."""

# ============================================================================
# Imports
# ============================================================================

from types import SimpleNamespace

import pytest

from scripts.run import run_ci_pipeline

# ============================================================================
# Tests
# ============================================================================


@pytest.fixture(autouse=True)
def _clear_universal_gate_enforce_env(monkeypatch):
    monkeypatch.delenv(run_ci_pipeline.UNIVERSAL_GATE_MIRROR_ENFORCE_ENV, raising=False)


def test_build_steps_full_mode():
    steps = run_ci_pipeline._build_steps('full')  # noqa: SLF001
    assert [step['name'] for step in steps] == [
        'universal_gate',
        'hosted_ci_lint',
        'pre_commit',
        'policy',
        'tests',
    ]
    assert steps[0]['command'][-3:] == ['ci_full', '--source', 'ci_pipeline']
    assert steps[0]['required'] is False
    assert steps[1]['command'][1:3] == ['-m', 'scripts.maintenance.hosted_ci_validation']
    assert '--gitlab-dry-run' in steps[1]['command']
    assert '--gitlab-include-jobs' in steps[1]['command']
    assert '--all-files' in steps[2]['command']
    assert '--mode' in steps[3]['command']
    assert steps[3]['command'][-1] == 'full'
    assert steps[4]['command'][-1] == 'scripts.run.run_tests'


def test_build_steps_fast_mode():
    steps = run_ci_pipeline._build_steps('fast')  # noqa: SLF001
    assert steps[0]['name'] == 'universal_gate'
    assert steps[0]['command'][-3:] == ['ci_fast', '--source', 'ci_pipeline']
    assert steps[1]['name'] == 'hosted_ci_lint'
    assert '--all-files' not in steps[2]['command']
    assert 'local' in steps[3]['command']
    assert '--changed-only' in steps[3]['command']
    assert 'scripts.run.run_changed_tests' in steps[4]['command']
    assert '--fast' in steps[4]['command']
    assert '--fallback' in steps[4]['command']
    assert 'none' in steps[4]['command']


def test_build_steps_includes_template_check_when_enabled():
    steps = run_ci_pipeline._build_steps(  # noqa: SLF001
        'full',
        check_hosted_templates=True,
        hosted_templates_require_present=True,
    )
    assert steps[0]['name'] == 'universal_gate'
    assert steps[1]['name'] == 'template_check'
    assert 'scripts.sync.sync_ci_templates' in steps[1]['command']
    assert '--check' in steps[1]['command']
    assert '--require-present' in steps[1]['command']
    assert steps[2]['name'] == 'template_check'
    assert 'scripts.checks.check_ci_template_consistency' in steps[2]['command']


def test_select_steps_filters_requested_stages():
    steps = run_ci_pipeline._build_steps('full')  # noqa: SLF001
    selected = run_ci_pipeline._select_steps(  # noqa: SLF001
        steps,
        skip_template_check=False,
        skip_docs_opportunity_scan=False,
        skip_cross_platform_autofix=False,
        skip_refactor_opportunity_scan=False,
        skip_refactor_task_sync=False,
        skip_skill_opportunity_scan=False,
        skip_skill_task_sync=False,
        skip_hosted_ci_lint=False,
        skip_pre_commit=True,
        skip_policy=False,
        skip_tests=True,
    )
    assert [step['name'] for step in selected] == ['universal_gate', 'hosted_ci_lint', 'policy']


def test_select_steps_can_skip_template_check_stage():
    steps = run_ci_pipeline._build_steps('full', check_hosted_templates=True)  # noqa: SLF001
    selected = run_ci_pipeline._select_steps(  # noqa: SLF001
        steps,
        skip_template_check=True,
        skip_docs_opportunity_scan=False,
        skip_cross_platform_autofix=False,
        skip_refactor_opportunity_scan=False,
        skip_refactor_task_sync=False,
        skip_skill_opportunity_scan=False,
        skip_skill_task_sync=False,
        skip_hosted_ci_lint=False,
        skip_pre_commit=False,
        skip_policy=False,
        skip_tests=False,
    )
    assert [step['name'] for step in selected] == [
        'universal_gate',
        'hosted_ci_lint',
        'pre_commit',
        'policy',
        'tests',
    ]


def test_build_steps_can_include_docs_opportunity_scan():
    steps = run_ci_pipeline._build_steps('fast', auto_optimize_docs=True)  # noqa: SLF001
    assert steps[0]['name'] == 'universal_gate'
    assert steps[1]['name'] == 'docs_opportunity_scan'
    assert 'scripts.maintenance.auto_optimize_docs' in steps[1]['command']
    assert '--detect-only' in steps[1]['command']
    assert '--fail-on-unfixed' in steps[1]['command']
    assert steps[2]['name'] == 'hosted_ci_lint'


def test_build_steps_can_include_cross_platform_autofix():
    steps = run_ci_pipeline._build_steps('fast', auto_fix_cross_platform=True)  # noqa: SLF001
    assert steps[0]['name'] == 'universal_gate'
    assert steps[1]['name'] == 'cross_platform_autofix'
    assert 'scripts.checks.check_cross_platform_compat' in steps[1]['command']
    assert '--fix' in steps[1]['command']
    assert '--report-path' in steps[1]['command']
    assert 'var/reports/compliance/cross-platform-compat.json' in steps[1]['command']
    assert steps[2]['name'] == 'hosted_ci_lint'


def test_build_steps_can_include_refactor_scan_and_task_sync():
    steps = run_ci_pipeline._build_steps(  # noqa: SLF001
        'fast',
        auto_discover_refactor_opportunities=True,
        auto_sync_refactor_tasks=True,
    )
    assert steps[0]['name'] == 'universal_gate'
    assert steps[1]['name'] == 'refactor_opportunity_scan'
    assert 'scripts.maintenance.discover_refactor_opportunities' in steps[1]['command']
    assert steps[2]['name'] == 'refactor_task_sync'
    assert 'scripts.maintenance.sync_refactor_opportunity_tasks' in steps[2]['command']
    assert '--apply' in steps[2]['command']
    assert steps[3]['name'] == 'hosted_ci_lint'


def test_select_steps_can_skip_refactor_stages():
    steps = run_ci_pipeline._build_steps(  # noqa: SLF001
        'full',
        auto_discover_refactor_opportunities=True,
        auto_sync_refactor_tasks=True,
    )
    selected = run_ci_pipeline._select_steps(  # noqa: SLF001
        steps,
        skip_template_check=False,
        skip_docs_opportunity_scan=False,
        skip_cross_platform_autofix=False,
        skip_refactor_opportunity_scan=True,
        skip_refactor_task_sync=True,
        skip_skill_opportunity_scan=False,
        skip_skill_task_sync=False,
        skip_hosted_ci_lint=False,
        skip_pre_commit=False,
        skip_policy=False,
        skip_tests=False,
    )
    assert [step['name'] for step in selected] == [
        'universal_gate',
        'hosted_ci_lint',
        'pre_commit',
        'policy',
        'tests',
    ]


def test_validate_options_rejects_refactor_sync_without_discovery():
    args = SimpleNamespace(
        hosted_templates_require_present=False,
        check_hosted_templates=False,
        auto_sync_refactor_tasks=True,
        auto_discover_refactor_opportunities=False,
        auto_sync_skill_tasks=False,
        auto_discover_skill_opportunities=False,
    )
    with pytest.raises(ValueError, match='--auto-sync-refactor-tasks requires'):
        run_ci_pipeline._validate_options(args)  # noqa: SLF001


def test_build_steps_can_include_skill_scan_and_task_sync():
    steps = run_ci_pipeline._build_steps(  # noqa: SLF001
        'fast',
        auto_discover_skill_opportunities=True,
        auto_sync_skill_tasks=True,
    )
    assert steps[0]['name'] == 'universal_gate'
    assert steps[1]['name'] == 'skill_opportunity_scan'
    assert 'scripts.maintenance.discover_skill_opportunities' in steps[1]['command']
    assert steps[2]['name'] == 'skill_task_sync'
    assert 'scripts.maintenance.sync_skill_evolution_tasks' in steps[2]['command']
    assert '--apply' in steps[2]['command']
    assert steps[3]['name'] == 'hosted_ci_lint'


def test_select_steps_can_skip_skill_stages():
    steps = run_ci_pipeline._build_steps(  # noqa: SLF001
        'full',
        auto_discover_skill_opportunities=True,
        auto_sync_skill_tasks=True,
    )
    selected = run_ci_pipeline._select_steps(  # noqa: SLF001
        steps,
        skip_template_check=False,
        skip_docs_opportunity_scan=False,
        skip_cross_platform_autofix=False,
        skip_refactor_opportunity_scan=False,
        skip_refactor_task_sync=False,
        skip_skill_opportunity_scan=True,
        skip_skill_task_sync=True,
        skip_hosted_ci_lint=False,
        skip_pre_commit=False,
        skip_policy=False,
        skip_tests=False,
    )
    assert [step['name'] for step in selected] == [
        'universal_gate',
        'hosted_ci_lint',
        'pre_commit',
        'policy',
        'tests',
    ]


def test_select_steps_can_skip_hosted_ci_lint_stage():
    steps = run_ci_pipeline._build_steps('full')  # noqa: SLF001
    selected = run_ci_pipeline._select_steps(  # noqa: SLF001
        steps,
        skip_template_check=False,
        skip_docs_opportunity_scan=False,
        skip_cross_platform_autofix=False,
        skip_refactor_opportunity_scan=False,
        skip_refactor_task_sync=False,
        skip_skill_opportunity_scan=False,
        skip_skill_task_sync=False,
        skip_hosted_ci_lint=True,
        skip_pre_commit=False,
        skip_policy=False,
        skip_tests=False,
    )
    assert [step['name'] for step in selected] == [
        'universal_gate',
        'pre_commit',
        'policy',
        'tests',
    ]


def test_apply_pipeline_env_overrides_skips_policy_owned_hosted_ci_duplicate():
    env = run_ci_pipeline._apply_pipeline_env_overrides(  # noqa: SLF001
        {'PYTHONPATH': 'repo'},
    )

    assert env['PYTHONPATH'] == 'repo'
    assert env[run_ci_pipeline.POLICY_SKIP_HOSTED_CI_ENV] == '1'


def test_build_steps_can_enforce_universal_gate(monkeypatch):
    monkeypatch.setenv(run_ci_pipeline.UNIVERSAL_GATE_MIRROR_ENFORCE_ENV, '1')

    steps = run_ci_pipeline._build_steps('fast')  # noqa: SLF001

    assert steps[0]['required'] is True


def test_run_selected_steps_warns_on_optional_failure(monkeypatch):
    captured = []

    def _fake_runner(steps, **_kwargs):  # noqa: ANN001
        assert steps[0]['name'] == 'universal_gate'
        return (
            [
                {
                    'label': 'Compiling universal gate observe plan',
                    'required': False,
                    'exit_code': 7,
                    'command': ['python'],
                },
                {
                    'label': 'Running pre-commit',
                    'required': True,
                    'exit_code': 0,
                    'command': ['python'],
                },
            ],
            0,
        )

    monkeypatch.setattr(run_ci_pipeline, 'run_labeled_steps_with_records', _fake_runner)
    monkeypatch.setattr(run_ci_pipeline, 'emit_line', captured.append)

    code = run_ci_pipeline._run_selected_steps(  # noqa: SLF001
        [
            {
                'name': 'universal_gate',
                'label': 'Compiling universal gate observe plan',
                'command': ['python'],
                'required': False,
            }
        ],
        env={},
    )

    assert code == 0
    assert (
        captured[0]
        == 'WARN: Optional step failed: Compiling universal gate observe plan (exit code 7); continuing.'
    )


def test_validate_options_rejects_skill_sync_without_discovery():
    args = SimpleNamespace(
        hosted_templates_require_present=False,
        check_hosted_templates=False,
        auto_sync_refactor_tasks=False,
        auto_discover_refactor_opportunities=False,
        auto_sync_skill_tasks=True,
        auto_discover_skill_opportunities=False,
    )
    with pytest.raises(ValueError, match='--auto-sync-skill-tasks requires'):
        run_ci_pipeline._validate_options(args)  # noqa: SLF001


def test_enforce_docker_gate_policy_rejects_host_invocation(monkeypatch):
    monkeypatch.delenv(run_ci_pipeline.ALLOW_HOST_GATES_ENV, raising=False)
    monkeypatch.delenv(run_ci_pipeline.DOCKER_GATE_MARKER_ENV, raising=False)
    monkeypatch.setattr(run_ci_pipeline, '_is_hosted_ci_environment', lambda: False)
    with pytest.raises(RuntimeError, match='Local CI pipeline must run inside Docker gate'):
        run_ci_pipeline._enforce_docker_gate_policy()  # noqa: SLF001


def test_enforce_docker_gate_policy_allows_docker_marker(monkeypatch):
    monkeypatch.delenv(run_ci_pipeline.ALLOW_HOST_GATES_ENV, raising=False)
    monkeypatch.setenv(run_ci_pipeline.DOCKER_GATE_MARKER_ENV, '1')
    monkeypatch.setattr(run_ci_pipeline, '_is_hosted_ci_environment', lambda: False)
    run_ci_pipeline._enforce_docker_gate_policy()  # noqa: SLF001


def test_enforce_docker_gate_policy_allows_break_glass(monkeypatch):
    monkeypatch.setenv(run_ci_pipeline.ALLOW_HOST_GATES_ENV, '1')
    monkeypatch.delenv(run_ci_pipeline.DOCKER_GATE_MARKER_ENV, raising=False)
    monkeypatch.setattr(run_ci_pipeline, '_is_hosted_ci_environment', lambda: False)
    run_ci_pipeline._enforce_docker_gate_policy()  # noqa: SLF001
