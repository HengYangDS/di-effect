"""Tests for scripts.checks.check_guidelines_links."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace

import di_effect_tooling.cli.check_reporting as reporting_module
from scripts.checks import check_guidelines_links as module

# ============================================================================
# Helpers
# ============================================================================


def _write(path: Path, content: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding='utf-8')
    return path


# ============================================================================
# Tests
# ============================================================================


def test_collect_issues_flags_unlinked_guidelines_reference(tmp_path: Path):
    path = _write(
        tmp_path / 'notes.md',
        'See rules/guidelines.md before editing.\n',
    )

    issues = module._collect_issues(path, tmp_path)  # noqa: SLF001

    assert issues == ['notes.md:1 contains unlinked guidelines reference: rules/guidelines.md']


def test_run_emits_failure_report_when_unlinked_references_are_found(monkeypatch, tmp_path: Path):
    reports = []
    doc_path = tmp_path / 'notes.md'
    issues = ['notes.md:1 contains unlinked guidelines reference: rules/guidelines.md']

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_explicit_paths', lambda paths, root, include_var: [doc_path])
    monkeypatch.setattr(module, '_collect_issues', lambda path, root: issues)
    monkeypatch.setattr(
        reporting_module,
        'emit_report',
        lambda report, **kwargs: reports.append((report, kwargs)),
    )

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(paths=[Path('notes.md')], root='.', include_var=False)
    )

    assert exit_code == 1
    assert len(reports) == 1
    report, kwargs = reports[0]
    assert report == reporting_module.render_check_failure_report(
        'Guidelines link check',
        issues=issues,
        hint='replace with markdown links such as [rules/guidelines.md](../rules/guidelines.md)',
    )
    assert kwargs['level'] == 'error'
    assert kwargs['report_type'] == 'check_failure'
    assert kwargs['report_title'] == 'Guidelines link check'
    assert isinstance(kwargs['report_sections'], list)
    assert kwargs['report_sections']


def test_run_emits_success_when_all_guidelines_references_are_linked(monkeypatch, tmp_path: Path):
    messages = []
    doc_path = tmp_path / 'notes.md'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_explicit_paths', lambda paths, root, include_var: [doc_path])
    monkeypatch.setattr(module, '_collect_issues', lambda path, root: [])
    monkeypatch.setattr(reporting_module, 'emit_line', messages.append)

    exit_code = module._run(  # noqa: SLF001
        SimpleNamespace(paths=[Path('notes.md')], root='.', include_var=False)
    )

    assert exit_code == 0
    assert messages == ['Guidelines link check passed.']
