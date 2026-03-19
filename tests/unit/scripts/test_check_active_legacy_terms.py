"""Tests for scripts.checks.check_active_legacy_terms."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from scripts.checks import check_active_legacy_terms as module

# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_reports_missing_target_file(tmp_path: Path):
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert len(issues) == 1
    assert 'missing target file' in issues[0]


def test_collect_issues_flags_forbidden_legacy_term_without_context(tmp_path: Path):
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('TaskMaster runtime remains enabled.\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert len(issues) == 1
    assert 'TaskMaster' in issues[0]


def test_collect_issues_allows_legacy_term_in_historical_context(tmp_path: Path):
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('Historical TaskMaster baseline kept for migration note.\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert issues == []


def test_collect_issues_passes_without_forbidden_terms(tmp_path: Path):
    target = tmp_path / 'docs' / 'active.md'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text('Control plane remains provider-agnostic in active mode.\n', encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('docs/active.md',),
    )
    assert issues == []


def test_collect_issues_allows_sentinel_token_declaration_lines(tmp_path: Path):
    target = tmp_path / 'scripts' / 'checks' / 'check_work_tracking_provider_contract.py'
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("    'taskmaster',\n", encoding='utf-8')
    issues = module._collect_issues(  # noqa: SLF001
        tmp_path,
        targets=('scripts/checks/check_work_tracking_provider_contract.py',),
    )
    assert issues == []
