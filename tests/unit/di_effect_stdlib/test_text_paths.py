"""Tests for text path scanning helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_stdlib.io.path_scan as paths

# ============================================================================
# Tests
# ============================================================================


def test_iter_repo_paths_by_suffix_skips_roots(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    doc_path = docs_dir / "a.md"
    doc_path.write_text("ok", encoding="utf-8")

    skip_dir = tmp_path / "var"
    skip_dir.mkdir()
    (skip_dir / "skip.md").write_text("no", encoding="utf-8")

    gitlab_local_dir = tmp_path / ".gitlab-ci-local"
    gitlab_local_dir.mkdir()
    transient_path = gitlab_local_dir / "transient.md"
    transient_path.write_text("no", encoding="utf-8")

    results = paths.iter_repo_paths_by_suffix(tmp_path, suffixes=(".md",))
    assert doc_path in results
    assert all(path.name != "skip.md" for path in results)
    assert transient_path not in results


def test_iter_repo_paths_by_suffix_expands_relative(tmp_path: Path) -> None:
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    note_path = notes_dir / "note.md"
    note_path.write_text("ok", encoding="utf-8")

    results = paths.iter_repo_paths_by_suffix(tmp_path, [Path("notes")], suffixes=(".md",))
    assert results == [note_path]


def test_iter_repo_paths_by_suffix_expands_files_and_deduplicates(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    doc_path = docs_dir / "a.md"
    doc_path.write_text("ok", encoding="utf-8")
    (docs_dir / "skip.txt").write_text("no", encoding="utf-8")

    results = paths.iter_repo_paths_by_suffix(
        tmp_path,
        [Path("docs"), Path("docs") / "a.md", Path("docs") / "skip.txt"],
        suffixes=(".md",),
    )
    assert results == [doc_path]


def test_iter_repo_paths_by_suffix_outside_root_is_ignored(tmp_path: Path) -> None:
    outside_root = tmp_path.parent / "outside"
    outside_root.mkdir(exist_ok=True)
    outside_path = outside_root / "outside.md"
    outside_path.write_text("no", encoding="utf-8")

    results = paths.iter_repo_paths_by_suffix(tmp_path, [outside_path], suffixes=(".md",))
    assert results == []


def test_iter_repo_paths_by_suffix_custom_skip_roots(tmp_path: Path) -> None:
    keep_dir = tmp_path / "var"
    keep_dir.mkdir()
    keep_path = keep_dir / "keep.md"
    keep_path.write_text("ok", encoding="utf-8")

    default_results = paths.iter_repo_paths_by_suffix(tmp_path, suffixes=(".md",))
    assert keep_path not in default_results

    override_results = paths.iter_repo_paths_by_suffix(
        tmp_path, skip_roots=set(), skip_parts=set(), suffixes=(".md",)
    )
    assert keep_path in override_results


def test_iter_repo_paths_by_suffix_skips_parts(tmp_path: Path) -> None:
    docs_dir = tmp_path / "docs"
    docs_dir.mkdir()
    doc_path = docs_dir / "a.md"
    doc_path.write_text("ok", encoding="utf-8")

    cache_dir = tmp_path / "__pycache__"
    cache_dir.mkdir()
    cache_path = cache_dir / "skip.md"
    cache_path.write_text("no", encoding="utf-8")

    results = paths.iter_repo_paths_by_suffix(tmp_path, suffixes=(".md",))
    assert doc_path in results
    assert cache_path not in results

    override_results = paths.iter_repo_paths_by_suffix(
        tmp_path,
        skip_parts=set(),
        suffixes=(".md",),
    )
    assert cache_path in override_results
