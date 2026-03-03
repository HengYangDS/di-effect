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


def test_select_steps_filters_requested_stages():
    steps = run_ci_pipeline._build_steps('full')  # noqa: SLF001
    selected = run_ci_pipeline._select_steps(  # noqa: SLF001
        steps,
        skip_pre_commit=True,
        skip_policy=False,
        skip_tests=True,
    )
    assert [step['name'] for step in selected] == ['policy']
