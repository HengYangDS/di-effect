"""Tests for markdown path helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_stdlib.text import markdown_paths

# ============================================================================
# Tests
# ============================================================================


def test_iter_markdown_paths_skips_roots(tmp_path):
    docs_dir = tmp_path / 'docs'
    docs_dir.mkdir()
    doc_path = docs_dir / 'a.md'
    doc_path.write_text('ok', encoding='utf-8')

    skip_dir = tmp_path / 'var'
    skip_dir.mkdir()
    (skip_dir / 'skip.md').write_text('no', encoding='utf-8')

    results = markdown_paths.iter_markdown_paths(tmp_path)
    assert doc_path in results
    assert all(path.name != 'skip.md' for path in results)


def test_iter_markdown_paths_expands_relative(tmp_path):
    notes_dir = tmp_path / 'notes'
    notes_dir.mkdir()
    note_path = notes_dir / 'note.md'
    note_path.write_text('ok', encoding='utf-8')

    results = markdown_paths.iter_markdown_paths(tmp_path, [Path('notes')])
    assert results == [note_path]


def test_iter_markdown_paths_expands_files_and_deduplicates(tmp_path):
    docs_dir = tmp_path / 'docs'
    docs_dir.mkdir()
    doc_path = docs_dir / 'a.md'
    doc_path.write_text('ok', encoding='utf-8')
    (docs_dir / 'skip.txt').write_text('no', encoding='utf-8')

    results = markdown_paths.iter_markdown_paths(
        tmp_path,
        [Path('docs'), Path('docs') / 'a.md', Path('docs') / 'skip.txt'],
    )
    assert results == [doc_path]


def test_iter_markdown_paths_outside_root_is_ignored(tmp_path):
    outside_root = tmp_path.parent / 'outside'
    outside_root.mkdir(exist_ok=True)
    outside_path = outside_root / 'outside.md'
    outside_path.write_text('no', encoding='utf-8')

    results = markdown_paths.iter_markdown_paths(tmp_path, [outside_path])
    assert results == []


def test_iter_markdown_paths_custom_skip_roots(tmp_path):
    keep_dir = tmp_path / 'var'
    keep_dir.mkdir()
    keep_path = keep_dir / 'keep.md'
    keep_path.write_text('ok', encoding='utf-8')

    default_results = markdown_paths.iter_markdown_paths(tmp_path)
    assert keep_path not in default_results

    override_results = markdown_paths.iter_markdown_paths(tmp_path, skip_roots=set())
    assert keep_path in override_results
