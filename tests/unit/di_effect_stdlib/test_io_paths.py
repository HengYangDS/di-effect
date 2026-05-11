"""Tests for stdlib path helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

import di_effect_stdlib.io.paths as path_utils

# ============================================================================
# Tests
# ============================================================================


def test_normalize_path_relative(tmp_path: Path) -> None:
    base = tmp_path
    rel = Path('foo') / 'bar'
    assert path_utils.normalize_path(rel, base) == base / rel


def test_normalize_path_absolute(tmp_path: Path) -> None:
    base = tmp_path
    abs_path = base / 'abs'
    assert path_utils.normalize_path(abs_path, base) == abs_path


def test_format_path_relative(tmp_path: Path) -> None:
    path = tmp_path / 'a' / 'b'
    path.parent.mkdir(parents=True)
    path.write_text('x', encoding='utf-8')
    assert path_utils.format_path(path, tmp_path) == 'a/b'


def test_format_path_outside_root(tmp_path: Path) -> None:
    other = tmp_path.parent / 'outside'
    assert path_utils.format_path(other, tmp_path) == str(other)
