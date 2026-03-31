"""Tests for scripts.checks.check_active_legacy_terms."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_tooling.cli.check_rendering as rendering_module
import di_effect_tooling.cli.check_reporting as reporting_module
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


def test_main_emits_failure_report_when_active_scope_uses_legacy_terms(monkeypatch, tmp_path: Path):
    reports = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(
        module,
        '_collect_issues',
        lambda _root: ['docs/active.md:1: forbidden legacy term "TaskMaster" in active scope'],
    )  # noqa: SLF001
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module.main()

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == rendering_module.render_check_failure_report(
        'Active-scope legacy term',
        issues=['docs/active.md:1: forbidden legacy term "TaskMaster" in active scope'],
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Active-scope legacy term'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_main_emits_success_when_active_scope_is_clean(monkeypatch, tmp_path: Path):
    messages = []

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)  # noqa: SLF001
    monkeypatch.setattr(module, '_collect_issues', lambda _root: [])  # noqa: SLF001
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module.main()

    assert exit_code == 0
    assert messages == ['Active-scope legacy term passed.']
