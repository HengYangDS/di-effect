"""Tests for governed-doc naming runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.governance.naming.naming as module
from di_effect_tooling.docs.governance.naming.naming import _validate_naming
from tests._docs_check_reporting_assertions import assert_check_success
from tests._docs_check_reporting_assertions import assert_failure_report
from tests._docs_check_reporting_assertions import capture_lines
from tests._docs_check_reporting_assertions import capture_reports
from tests._namespace import TestNamespace

# ============================================================================
# Tests
# ============================================================================


def test_validate_naming_allows_readme_exception(tmp_path: Path) -> None:
    path = tmp_path / 'reference' / 'README.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# Readme\n', encoding='utf-8')

    assert _validate_naming(path, tmp_path) == []


def test_validate_naming_rejects_docs_changelog_after_root_promotion(tmp_path: Path) -> None:
    path = tmp_path / 'operations' / 'release' / 'CHANGELOG.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# Changelog\n', encoding='utf-8')

    assert _validate_naming(path, tmp_path) == [
        'Invalid file name (expected lowercase-kebab): operations/release/CHANGELOG.md'
    ]


def test_validate_naming_allows_versioned_release_notes_in_release_hub(tmp_path: Path) -> None:
    path = tmp_path / 'operations' / 'release' / 'release-notes-v0.3.1.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# Release Notes\n', encoding='utf-8')

    assert _validate_naming(path, tmp_path) == []


def test_validate_naming_rejects_versioned_release_notes_outside_release_hub(
    tmp_path: Path,
) -> None:
    path = tmp_path / 'guides' / 'release-notes-v0.3.1.md'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# Release Notes\n', encoding='utf-8')

    assert _validate_naming(path, tmp_path) == [
        'Invalid file name (expected lowercase-kebab): guides/release-notes-v0.3.1.md'
    ]


def test_validate_convention_inventory_flags_stale_exception(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / 'guides').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'guides' / 'README.md').write_text('# Guides\n', encoding='utf-8')
    monkeypatch.setattr(module, 'DOCS_CONVENTION_FILES', ('README.md', 'CHANGELOG.md'))

    errors = module._validate_convention_inventory(tmp_path, repo=tmp_path)

    assert errors == [
        f'Configured docs convention filename not found under {tmp_path.as_posix()}: CHANGELOG.md'
    ]


def test_validate_ordered_dir_inventory_flags_stale_exception(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / 'guides').mkdir(parents=True, exist_ok=True)
    (tmp_path / 'guides' / 'overview.md').write_text('# Guides\n', encoding='utf-8')
    monkeypatch.setattr(module, 'ORDERED_DIRS', {'series'})

    errors = module._validate_ordered_dir_inventory(tmp_path, repo=tmp_path)

    assert errors == [f'Configured ordered dir not found under {tmp_path.as_posix()}: series']


def test_validate_exempt_dir_inventory_flags_stale_exception(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    generated = tmp_path / '_generated'
    generated.mkdir(parents=True, exist_ok=True)
    (generated / 'index.md').write_text('# Generated\n', encoding='utf-8')
    monkeypatch.setattr(module, 'EXEMPT_DIRS', {'_generated', '_retired'})

    errors = module._validate_exempt_dir_inventory(tmp_path, repo=tmp_path)

    assert errors == [f'Configured exempt dir not found under {tmp_path.as_posix()}: _retired']


def test_run_emits_failure_report_when_doc_names_violate_policy(
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    reports = capture_reports(monkeypatch)
    docs_root = tmp_path / 'docs'
    doc_path = docs_root / 'bad_name.md'
    issues = [
        f'Configured ordered dir not found under {tmp_path.as_posix()}: series',
        'docs/bad_name.md: filename must use lowercase-kebab-case',
    ]

    docs_root.mkdir()
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_validate_convention_inventory', lambda root, repo: [])
    monkeypatch.setattr(module, '_validate_ordered_dir_inventory', lambda root, repo: [issues[0]])
    monkeypatch.setattr(module, '_validate_exempt_dir_inventory', lambda root, repo: [])
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path])
    monkeypatch.setattr(module, 'is_translation_backup', lambda path: False)
    monkeypatch.setattr(module, '_validate_naming', lambda path, root: [issues[1]])

    exit_code = module.run(TestNamespace(root='docs', paths=[]))

    assert exit_code == 1
    assert_failure_report(
        reports,
        'Doc naming',
        issues=issues,
        hint='rename markdown files to governed kebab-case, ordered-series, or ADR naming patterns',
    )


def test_run_emits_success_when_doc_names_are_valid(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    messages = capture_lines(monkeypatch)
    docs_root = tmp_path / 'docs'
    doc_path = docs_root / 'guide.md'

    docs_root.mkdir()
    monkeypatch.setattr(module, 'repo_root', lambda: tmp_path)
    monkeypatch.setattr(module, '_validate_convention_inventory', lambda root, repo: [])
    monkeypatch.setattr(module, '_validate_ordered_dir_inventory', lambda root, repo: [])
    monkeypatch.setattr(module, '_validate_exempt_dir_inventory', lambda root, repo: [])
    monkeypatch.setattr(module, 'resolve_doc_paths', lambda *args, **kwargs: [doc_path])
    monkeypatch.setattr(module, 'is_translation_backup', lambda path: False)
    monkeypatch.setattr(module, '_validate_naming', lambda path, root: [])

    exit_code = module.run(TestNamespace(root='docs', paths=[]))

    assert exit_code == 0
    assert_check_success(messages, 'Doc naming')
