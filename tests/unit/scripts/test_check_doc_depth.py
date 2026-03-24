"""Tests for scripts.checks.check_doc_depth."""

from typing import List
from pathlib import Path

import pytest

from scripts.checks.check_doc_depth import (
    DEFAULT_MAX_DEPTH,
    EXEMPT_DIRS,
    find_deep_directories,
    main,
)


# ============================================================================
# find_deep_directories
# ============================================================================


def _make_tree(tmp_path: Path, dirs: List[str]) -> None:
    for d in dirs:
        (tmp_path / d).mkdir(parents=True, exist_ok=True)


def test_empty_directory(tmp_path: Path) -> None:
    assert find_deep_directories(tmp_path) == []


def test_within_limit(tmp_path: Path) -> None:
    _make_tree(tmp_path, ['a/b/c'])  # depth 3 == limit
    assert find_deep_directories(tmp_path, max_depth=3) == []


def test_exceeds_limit(tmp_path: Path) -> None:
    _make_tree(tmp_path, ['a/b/c/d'])  # depth 4
    violations = find_deep_directories(tmp_path, max_depth=3)
    assert len(violations) == 1
    rel, depth = violations[0]
    assert depth == 4
    assert str(rel) == str(Path('a/b/c/d'))


def test_exempt_dirs_skipped(tmp_path: Path) -> None:
    _make_tree(tmp_path, ['_build/a/b/c/d/e'])
    assert find_deep_directories(tmp_path, max_depth=1) == []


def test_custom_exempt(tmp_path: Path) -> None:
    _make_tree(tmp_path, ['vendor/a/b/c/d'])
    assert find_deep_directories(tmp_path, max_depth=1, exempt=('vendor',)) == []


def test_nonexistent_root(tmp_path: Path) -> None:
    assert find_deep_directories(tmp_path / 'nope') == []


# ============================================================================
# main (CLI)
# ============================================================================


def test_main_ok(tmp_path: Path) -> None:
    _make_tree(tmp_path, ['a/b'])
    assert main(['--root', str(tmp_path), '--max-depth', '3']) == 0


def test_main_fail(tmp_path: Path) -> None:
    _make_tree(tmp_path, ['a/b/c/d'])
    assert main(['--root', str(tmp_path), '--max-depth', '3']) == 1


def test_main_missing_root(tmp_path: Path) -> None:
    assert main(['--root', str(tmp_path / 'nope')]) == 1
