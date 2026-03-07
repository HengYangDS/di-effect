"""Tests for scripts.checks.check_opportunity_discovery_scope."""

# ============================================================================
# Imports
# ============================================================================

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
