"""Tests for CI pipeline step planning helpers."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.repo.ci.pipeline.steps as steps
from tests._namespace import TestNamespace

# ============================================================================
# Private Helpers
# ============================================================================


def _build_flags(**overrides: object) -> steps.BuildFlags:
    """Build pipeline flags with explicit defaults."""
    payload = {
        'check_hosted_templates': False,
        'auto_optimize_docs': False,
        'auto_fix_cross_platform': False,
        'hosted_templates_require_present': False,
    }
    payload.update(overrides)
    return steps.BuildFlags(**payload)


def _skip_flags(**overrides: object) -> steps.SkipFlags:
    """Build skip flags with explicit defaults."""
    payload = {
        'skip_template_check': False,
        'skip_docs_opportunity_scan': False,
        'skip_cross_platform_autofix': False,
        'skip_hosted_ci_lint': False,
        'skip_pre_commit': False,
        'skip_policy': False,
        'skip_tests': False,
    }
    payload.update(overrides)
    return steps.SkipFlags(**payload)


# ============================================================================
# Tests
# ============================================================================


def test_build_steps_full_mode() -> None:
    """Full mode plans the remaining registered CI stages."""
    result = steps.build_steps('full')

    assert [step['name'] for step in result] == ['pre_commit', 'policy', 'tests']
    assert '--all-files' in result[0]['command']
    assert result[1]['command'][:4] == ['di-effect', 'policy', 'run', '--mode']
    assert result[1]['command'] == [
        'di-effect',
        'policy',
        'run',
        '--mode',
        'full',
        '--profile',
        'full-cached',
    ]
    assert result[2]['command'][:3] == ['di-effect', 'test', 'run']
    assert '--no-cov-fail' in result[2]['command']


def test_build_steps_fast_mode() -> None:
    """Fast mode uses changed-only policy and changed-test commands."""
    result = steps.build_steps('fast')

    assert [step['name'] for step in result] == ['pre_commit', 'policy', 'tests']
    assert '--all-files' not in result[0]['command']
    assert result[1]['command'] == [
        'di-effect',
        'policy',
        'run',
        '--mode',
        'local',
        '--profile',
        'fast-cached',
        '--changed-only',
    ]
    assert result[2]['command'][:3] == ['di-effect', 'test', 'changed']
    assert '--fast' in result[2]['command']
    assert '--fallback' in result[2]['command']
    assert 'none' in result[2]['command']


def test_build_steps_fast_mode_uses_explicit_governance_manifest() -> None:
    """Fast policy and changed-test commands can receive an explicit manifest."""
    result = steps.build_steps(
        'fast',
        governance_facts_manifest='var/tmp/ci/gitlab-local/governance-facts.json',
    )

    assert result[1]['command'][5:7] == ['--profile', 'fast-cached']
    assert result[1]['command'][-2:] == [
        '--governance-facts-manifest',
        'var/tmp/ci/gitlab-local/governance-facts.json',
    ]
    assert result[2]['command'][-2:] == [
        '--governance-facts-manifest',
        'var/tmp/ci/gitlab-local/governance-facts.json',
    ]


def test_build_steps_includes_template_sync_when_enabled() -> None:
    """Hosted-template mode only keeps the registered template sync command."""
    result = steps.build_steps(
        'full',
        flags=_build_flags(
            check_hosted_templates=True,
            hosted_templates_require_present=True,
        ),
    )

    assert result[0]['name'] == 'template_check'
    assert result[0]['command'][:4] == ['di-effect', 'ci', 'templates', 'sync']
    assert '--check' in result[0]['command']
    assert '--require-present' in result[0]['command']
    assert [step['name'] for step in result[1:]] == ['pre_commit', 'policy', 'tests']


def test_select_steps_filters_requested_stages() -> None:
    """Skip flags remove matching planned stages."""
    selected = steps.select_steps(
        steps.build_steps('full'),
        skip_flags=_skip_flags(skip_pre_commit=True, skip_tests=True),
    )

    assert [step['name'] for step in selected] == ['policy']


def test_select_steps_can_skip_template_check_stage() -> None:
    """Template-sync stages stay skippable by their legacy stage name."""
    selected = steps.select_steps(
        steps.build_steps('full', flags=_build_flags(check_hosted_templates=True)),
        skip_flags=_skip_flags(skip_template_check=True),
    )

    assert [step['name'] for step in selected] == ['pre_commit', 'policy', 'tests']


def test_build_steps_can_include_docs_opportunity_scan() -> None:
    """Docs opportunity scans remain an optional pre-core stage."""
    result = steps.build_steps('fast', flags=_build_flags(auto_optimize_docs=True))

    assert result[0]['name'] == 'docs_opportunity_scan'
    assert result[0]['command'] == steps.docs_command_kernel.build_docs_automation_command(
        apply=False,
        checks=False,
        fallback_full_scope=False,
        fail_on_unfixed=True,
    )
    assert [step['name'] for step in result[1:]] == ['pre_commit', 'policy', 'tests']


def test_build_steps_can_include_cross_platform_autofix() -> None:
    """Cross-platform autofix remains an optional pre-core stage."""
    result = steps.build_steps('fast', flags=_build_flags(auto_fix_cross_platform=True))

    assert result[0]['name'] == 'cross_platform_autofix'
    assert result[0]['command'] == steps.build_repo_portability_check_command(
        'cross-platform',
        '--fix',
        '--report-path',
        steps.CROSS_PLATFORM_REPORT_PATH,
    )
    assert [step['name'] for step in result[1:]] == ['pre_commit', 'policy', 'tests']


def test_validate_options_rejects_require_present_without_template_check() -> None:
    """Template presence enforcement requires the template sync stage."""
    args = TestNamespace(
        hosted_templates_require_present=True,
        check_hosted_templates=False,
    )

    with pytest.raises(ValueError, match='--hosted-templates-require-present requires'):
        steps.validate_options(args)
