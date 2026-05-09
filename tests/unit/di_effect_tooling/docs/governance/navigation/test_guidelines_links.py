"""Tests for guidelines-links governance runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.governance.navigation.guidelines_links as module
from tests._factories import write_text_fixture
from tests._namespace import TestNamespace
from tests.unit.di_effect_tooling.docs.reporting.checks import assert_check_success
from tests.unit.di_effect_tooling.docs.reporting.checks import assert_failure_report
from tests.unit.di_effect_tooling.docs.reporting.checks import capture_lines
from tests.unit.di_effect_tooling.docs.reporting.checks import capture_reports

# ============================================================================
# Tests
# ============================================================================


def test_collect_guidelines_link_issues_flags_unlinked_guidelines_reference(
    tmp_path: Path,
) -> None:
    path = write_text_fixture(
        tmp_path / 'notes.md',
        'See rules/guidelines.md before editing.\n',
    )

    issues = module._collect_guidelines_link_issues(path, tmp_path)

    assert issues == ['notes.md:1 contains unlinked guidelines reference: rules/guidelines.md']


def test_run_emits_failure_report_when_unlinked_references_are_found(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    doc_path = tmp_path / 'notes.md'
    issues = ['notes.md:1 contains unlinked guidelines reference: rules/guidelines.md']

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_explicit_paths', lambda paths, root, include_var: [doc_path])
    monkeypatch.setattr(module, '_collect_guidelines_link_issues', lambda path, root: issues)

    exit_code = module.run(TestNamespace(paths=[Path('notes.md')], root='.', include_var=False))

    assert exit_code == 1
    assert_failure_report(
        reports,
        'Guidelines link check',
        issues=issues,
        hint='replace with markdown links such as [rules/guidelines.md](../rules/guidelines.md)',
    )


def test_run_emits_success_when_all_guidelines_references_are_linked(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    messages = capture_lines(monkeypatch)
    doc_path = tmp_path / 'notes.md'

    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_iter_explicit_paths', lambda paths, root, include_var: [doc_path])
    monkeypatch.setattr(module, '_collect_guidelines_link_issues', lambda path, root: [])

    exit_code = module.run(TestNamespace(paths=[Path('notes.md')], root='.', include_var=False))

    assert exit_code == 0
    assert_check_success(messages, 'Guidelines link check')
