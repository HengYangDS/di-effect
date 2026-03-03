"""Tests for scripts.run.run_ci_pipeline helpers."""

# ============================================================================
# Imports
# ============================================================================

from scripts.run import run_ci_pipeline

# ============================================================================
# Tests
# ============================================================================


def test_build_steps_full_mode():
    steps = run_ci_pipeline._build_steps('full')  # noqa: SLF001
    assert [step['name'] for step in steps] == ['pre_commit', 'policy', 'tests']
    assert '--all-files' in steps[0]['command']
    assert '--mode' in steps[1]['command']
    assert steps[1]['command'][-1] == 'full'
    assert steps[2]['command'][-1] == 'scripts.run.run_tests'


def test_build_steps_fast_mode():
    steps = run_ci_pipeline._build_steps('fast')  # noqa: SLF001
    assert '--all-files' not in steps[0]['command']
    assert steps[1]['command'][-1] == 'fast'
    assert '--fast' in steps[2]['command']


def test_build_steps_includes_template_check_when_enabled():
    steps = run_ci_pipeline._build_steps(  # noqa: SLF001
        'full',
        check_hosted_templates=True,
        hosted_templates_require_present=True,
    )
    assert steps[0]['name'] == 'template_check'
    assert 'scripts.sync.sync_ci_templates' in steps[0]['command']
    assert '--check' in steps[0]['command']
    assert '--require-present' in steps[0]['command']


def test_select_steps_filters_requested_stages():
    steps = run_ci_pipeline._build_steps('full')  # noqa: SLF001
    selected = run_ci_pipeline._select_steps(  # noqa: SLF001
        steps,
        skip_template_check=False,
        skip_docs_opportunity_scan=False,
        skip_cross_platform_autofix=False,
        skip_pre_commit=True,
        skip_policy=False,
        skip_tests=True,
    )
    assert [step['name'] for step in selected] == ['policy']


def test_select_steps_can_skip_template_check_stage():
    steps = run_ci_pipeline._build_steps('full', check_hosted_templates=True)  # noqa: SLF001
    selected = run_ci_pipeline._select_steps(  # noqa: SLF001
        steps,
        skip_template_check=True,
        skip_docs_opportunity_scan=False,
        skip_cross_platform_autofix=False,
        skip_pre_commit=False,
        skip_policy=False,
        skip_tests=False,
    )
    assert [step['name'] for step in selected] == ['pre_commit', 'policy', 'tests']


def test_build_steps_can_include_docs_opportunity_scan():
    steps = run_ci_pipeline._build_steps('fast', auto_optimize_docs=True)  # noqa: SLF001
    assert steps[0]['name'] == 'docs_opportunity_scan'
    assert 'scripts.maintenance.auto_optimize_docs' in steps[0]['command']
    assert '--detect-only' in steps[0]['command']
    assert '--fail-on-unfixed' in steps[0]['command']


def test_build_steps_can_include_cross_platform_autofix():
    steps = run_ci_pipeline._build_steps('fast', auto_fix_cross_platform=True)  # noqa: SLF001
    assert steps[0]['name'] == 'cross_platform_autofix'
    assert 'scripts.checks.check_cross_platform_compat' in steps[0]['command']
    assert '--fix' in steps[0]['command']
    assert '--report-path' in steps[0]['command']
    assert 'var/reports/compliance/cross-platform-compat.json' in steps[0]['command']
