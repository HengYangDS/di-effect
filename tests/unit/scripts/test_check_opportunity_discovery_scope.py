"""Tests for scripts.checks.check_opportunity_discovery_scope."""

# ============================================================================
# Imports
# ============================================================================

import di_effect_tooling.cli.check_reporting as reporting_module
import di_effect_tooling.cli.output as output_module
from scripts.checks import check_opportunity_discovery_scope as check_scope

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_passes_for_current_scope():
    issues = check_scope._collect_issues()  # noqa: SLF001
    assert issues == []


def test_collect_issues_detects_missing_required_surfaces():
    issues = check_scope._collect_issues(  # noqa: SLF001
        refactor_prefixes=('packages/', 'scripts/'),
        skill_rule_prefixes=('packages/', 'tools/'),
    )
    assert any(
        'discover_refactor_opportunities.PYTHON_PROFILE_PREFIXES missing `examples/`' in issue
        for issue in issues
    )
    assert any(
        'discover_refactor_opportunities.PYTHON_PROFILE_PREFIXES missing `tests/`' in issue
        for issue in issues
    )
    assert any(
        'discover_skill_opportunities.PATH_DOMAIN_RULES missing `scripts/`' in issue
        for issue in issues
    )
    assert any(
        'discover_skill_opportunities.PATH_DOMAIN_RULES missing `examples/`' in issue
        for issue in issues
    )


def test_collect_issues_detects_include_tests_default_regression(monkeypatch):
    monkeypatch.setattr(check_scope.graph_index._DEFAULTS, 'include_tests', False)  # noqa: SLF001
    issues = check_scope._collect_issues()  # noqa: SLF001
    assert any(
        'scripts.maintenance.build_repo_graph_index._DEFAULTS.include_tests must be True' in issue
        for issue in issues
    )


def test_main_emits_failure_report(monkeypatch, capsys):
    monkeypatch.delenv(output_module.LOG_JSON_ENV, raising=False)
    monkeypatch.setattr(
        check_scope,
        '_collect_issues',
        lambda: ['discover_refactor_opportunities.PYTHON_PROFILE_PREFIXES missing `tests/`'],
    )
    monkeypatch.setattr(
        check_scope,
        '_format_scope_snapshot',
        lambda: {
            'refactor_prefixes': ['packages/', 'scripts/'],
            'skill_rule_prefixes': ['packages/', 'tools/'],
            'include_tests_defaults': {
                'audit_process_lifecycle': True,
                'build_repo_graph_index': False,
            },
        },
    )

    exit_code = check_scope.main()
    output = capsys.readouterr().out

    assert exit_code == 1
    assert 'Opportunity Discovery Scope' in output
    assert 'Summary' in output
    assert 'Issues' in output
    assert 'Refactor Prefixes' in output
    assert 'Skill Rule Prefixes' in output
    assert 'include_tests Defaults' in output
    assert 'missing `tests/`' in output


def test_main_emits_success_when_scope_is_covered(monkeypatch):
    messages = []

    monkeypatch.setattr(check_scope, '_collect_issues', list)
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = check_scope.main()

    assert exit_code == 0
    assert messages == ['Opportunity discovery scope passed.']
