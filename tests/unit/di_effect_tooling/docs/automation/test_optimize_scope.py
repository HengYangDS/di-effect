"""Tests for docs auto-optimization scope runtime."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import pytest

import di_effect_tooling.docs.automation.optimize.scope as optimize_scope

# ============================================================================
# Tests
# ============================================================================


def test_resolve_scope_filters_changed_markdown_files(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    readme = tmp_path / 'README.md'
    readme.write_text('# README\n', encoding='utf-8')
    guide = tmp_path / 'docs' / 'guide.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('# Guide\n', encoding='utf-8')
    (tmp_path / 'notes.txt').write_text('ignore\n', encoding='utf-8')
    monkeypatch.setattr(
        optimize_scope,
        'git_changed_files',
        lambda root, base, head: ['README.md', 'notes.txt', 'docs/guide.md', 'README.md'],
    )

    resolved = optimize_scope.resolve_scope(
        root=tmp_path,
        explicit_paths=[],
        base='HEAD~1',
        head='HEAD',
        fallback_full_scope=False,
    )

    assert [path.relative_to(tmp_path).as_posix() for path in resolved] == [
        'README.md',
        'docs/guide.md',
    ]


def test_resolve_scope_falls_back_to_default_doc_paths(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    readme = tmp_path / 'README.md'
    readme.write_text('# README\n', encoding='utf-8')
    guide = tmp_path / 'docs' / 'guide.md'
    guide.parent.mkdir(parents=True, exist_ok=True)
    guide.write_text('# Guide\n', encoding='utf-8')
    monkeypatch.setattr(optimize_scope, 'git_changed_files', lambda root, base, head: [])

    resolved = optimize_scope.resolve_scope(
        root=tmp_path,
        explicit_paths=[],
        base=None,
        head=None,
        fallback_full_scope=True,
    )

    assert [path.relative_to(tmp_path).as_posix() for path in resolved] == [
        'README.md',
        'docs/guide.md',
    ]
