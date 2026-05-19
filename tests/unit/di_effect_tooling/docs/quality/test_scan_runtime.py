"""Tests for documentation quality path selector runtime."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from pathlib import Path

import pytest

import di_effect_tooling.docs.quality.markdown.lint_runtime as lint_runtime
import di_effect_tooling.docs.quality.scan_runtime as scan_runtime

# ============================================================================
# Private Helpers
# ============================================================================


def _write(path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('# Title\n', encoding='utf-8')


# ============================================================================
# Tests
# ============================================================================


def test_expand_markdown_path_selectors_uses_repo_relative_globs(tmp_path: Path) -> None:
    """Glob selectors expand through the shared repo-relative matcher."""
    _write(tmp_path / 'docs' / 'guide.md')
    _write(tmp_path / 'docs' / 'nested' / 'deep.md')
    _write(tmp_path / 'README.md')

    paths = scan_runtime.expand_markdown_path_selectors(
        [Path('docs/**/*.md')],
        root=tmp_path,
    )

    assert [path.relative_to(tmp_path).as_posix() for path in paths] == [
        'docs/guide.md',
        'docs/nested/deep.md',
    ]


def test_expand_markdown_path_selectors_uses_injected_matcher(tmp_path: Path) -> None:
    """Callers can inject a governed matcher without bypassing selector expansion."""
    _write(tmp_path / 'docs' / 'include.md')
    _write(tmp_path / 'docs' / 'skip.md')

    def _match(rel_path: str, patterns: Sequence[str]) -> bool:
        _ = patterns
        return rel_path == 'docs/include.md'

    paths = scan_runtime.expand_markdown_path_selectors(
        [Path('docs/*.md')],
        root=tmp_path,
        path_glob_matcher=_match,
    )

    assert [path.relative_to(tmp_path).as_posix() for path in paths] == ['docs/include.md']


def test_selected_markdown_paths_accepts_cli_string_paths(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """CLI string path arguments are normalized before shared path resolution."""
    _write(tmp_path / 'docs' / 'guide.md')
    monkeypatch.setattr(scan_runtime, 'repo_root', lambda: tmp_path)

    paths = scan_runtime.selected_markdown_paths(['docs/guide.md'])

    assert [path.relative_to(tmp_path).as_posix() for path in paths] == ['docs/guide.md']


def test_selected_markdown_paths_accepts_explicit_repo_markdown_outside_docs(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Explicit Markdown paths are not discarded just because they are outside docs/."""
    _write(tmp_path / 'openspec' / 'changes' / 'demo' / 'tasks.md')
    monkeypatch.setattr(scan_runtime, 'repo_root', lambda: tmp_path)

    paths = scan_runtime.selected_markdown_paths(['openspec/changes/demo/tasks.md'])

    assert [path.relative_to(tmp_path).as_posix() for path in paths] == [
        'openspec/changes/demo/tasks.md'
    ]


def test_emit_findings_carries_report_context(monkeypatch: pytest.MonkeyPatch) -> None:
    """Docs-quality scanners share one finding report owner, including rich success context."""
    calls = []
    monkeypatch.setattr(
        scan_runtime,
        'emit_issue_check_outcome',
        lambda title, **kwargs: calls.append((title, kwargs)) or 0,
    )

    assert (
        scan_runtime.emit_findings(
            'Doc depth',
            [],
            rows=[('Root', 'docs')],
            success_detail='clean',
        )
        == 0
    )

    assert calls == [
        (
            'Doc depth',
            {
                'issues': [],
                'rows': [('Root', 'docs')],
                'hint': None,
                'success_detail': 'clean',
            },
        )
    ]


def test_normalize_markdownlint_literal_paths_expands_glob_selectors(tmp_path: Path) -> None:
    """Markdownlint receives literal ``:path`` arguments after selector expansion."""
    _write(tmp_path / 'docs' / 'guide.md')
    _write(tmp_path / 'docs' / 'nested' / 'deep.md')

    literals = lint_runtime.normalize_markdownlint_literal_paths(
        [Path('docs/**/*.md')],
        tmp_path,
    )

    assert literals == [':docs/guide.md', ':docs/nested/deep.md']
