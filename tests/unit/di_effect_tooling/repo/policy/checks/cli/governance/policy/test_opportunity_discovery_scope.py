"""Tests for di_effect_tooling.repo.policy.checks.cli.governance.policy.scope.opportunity_discovery."""

# ============================================================================
# Imports
# ============================================================================

import pytest

import di_effect_tooling.cli.reporting.output as output_module
import di_effect_tooling.repo.policy.checks.cli.governance.policy.scope.opportunity_discovery as check_scope
from tests._policy_check_cli_reporting_support import capture_lines

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_passes_for_current_scope() -> None:
    issues = check_scope._collect_issues()  # noqa: SLF001
    assert issues == []


def test_collect_issues_detects_missing_required_surfaces() -> None:
    issues = check_scope._collect_issues(  # noqa: SLF001
        coverage_prefixes=(
            'packages/',
            'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/',
        ),
        skill_path_prefixes=('packages/', 'tools/'),
    )
    assert any(
        'skill_activation.coverage.required_roots missing `examples/`' in issue for issue in issues
    )
    assert any(
        'skill_activation.coverage.required_roots missing `tests/`' in issue for issue in issues
    )
    assert any('skill_activation.path_globs missing `tests/`' in issue for issue in issues)
    assert any('skill_activation.path_globs missing `examples/`' in issue for issue in issues)


def test_collect_issues_detects_include_tests_default_regression(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(check_scope, 'AUDIT_PROCESS_LIFECYCLE_DEFAULT_INCLUDE_TESTS', False)
    issues = check_scope._collect_issues()  # noqa: SLF001
    assert any(
        'di_effect_tooling.repo.autonomy.runtime.lifecycle_audit.DEFAULT_INCLUDE_TESTS must be True'
        in issue
        for issue in issues
    )


def test_collect_issues_detects_residue_boundary_include_tests_default_regression(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fake_run_command(*, include_tests: bool = False) -> int:
        return int(include_tests)

    monkeypatch.setattr(check_scope.residue_boundary_check, 'run_command', fake_run_command)

    issues = check_scope._collect_issues()  # noqa: SLF001

    assert any(
        (
            'di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.'
            'residue.run_command.include_tests must be True'
        )
        in issue
        for issue in issues
    )


def test_main_emits_failure_report(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(
        check_scope,
        '_collect_issues',
        lambda: ['skill_activation.coverage.required_roots missing `tests/`'],
    )
    monkeypatch.setattr(
        check_scope,
        '_format_scope_snapshot',
        lambda: {
            'coverage_prefixes': [
                'packages/',
                'packages/di-effect-tooling/src/di_effect_tooling/repo/commands/',
            ],
            'skill_path_prefixes': ['packages/', 'tools/'],
            'include_tests_defaults': {
                'audit_process_lifecycle': True,
            },
        },
    )

    exit_code = check_scope.main()
    output = capsys.readouterr().out

    assert exit_code == 1
    assert 'Opportunity Discovery Scope' in output
    assert 'Summary' in output
    assert 'Issues' in output
    assert 'Coverage Prefixes' in output
    assert 'Skill Path Prefixes' in output
    assert 'include_tests Defaults' in output
    assert 'missing `tests/`' in output


def test_main_emits_success_when_scope_is_covered(monkeypatch: pytest.MonkeyPatch) -> None:
    messages = capture_lines(monkeypatch)

    monkeypatch.setattr(check_scope, '_collect_issues', list)

    exit_code = check_scope.main()

    assert exit_code == 0
    assert messages == ['Opportunity discovery scope passed.']
