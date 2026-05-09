"""Tests for di_effect_tooling.docs.runtime.changed."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.docs.runtime.changed import collect_changed_markdown_targets

# ============================================================================
# Private Helpers
# ============================================================================


def _touch(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text('x\n', encoding='utf-8')
    return path


# ============================================================================
# Tests
# ============================================================================


def test_collect_changed_markdown_targets_filters_by_extension_and_existence(
    tmp_path: Path,
) -> None:
    root = tmp_path
    _touch(root / 'docs' / 'a.md')
    _touch(root / 'docs' / 'b.txt')
    selected = collect_changed_markdown_targets(
        ['docs/a.md', 'docs/b.txt', 'docs/missing.md'],
        root=root,
        include_ssot=True,
    )
    assert selected == [(root / 'docs' / 'a.md').resolve()]


def test_collect_changed_markdown_targets_excludes_ssot_when_disabled(tmp_path: Path) -> None:
    root = tmp_path
    _touch(root / 'docs' / 'guides' / 'guide.md')
    _touch(root / 'docs' / 'guide.md')
    selected = collect_changed_markdown_targets(
        ['docs/guides/guide.md', 'docs/guide.md'],
        root=root,
        include_ssot=False,
    )
    assert selected == [(root / 'docs' / 'guide.md').resolve()]


def test_collect_changed_markdown_targets_respects_roots_and_filter(tmp_path: Path) -> None:
    root = tmp_path
    keep = _touch(root / 'docs' / 'keep.md').resolve()
    _touch(root / 'docs' / 'skip.md')
    _touch(root / 'notes' / 'out.md')

    def _include(path: Path, _rel: str) -> bool:
        return path.name == 'keep.md'

    selected = collect_changed_markdown_targets(
        ['docs/keep.md', 'docs/skip.md', 'notes/out.md'],
        root=root,
        include_ssot=True,
        roots=[root / 'docs'],
        include_path=_include,
    )
    assert selected == [keep]
