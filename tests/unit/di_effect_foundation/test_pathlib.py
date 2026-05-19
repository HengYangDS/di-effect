"""Tests for pathlib foundation helpers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_foundation.stdlib.pathlib import is_relative_to
from di_effect_foundation.stdlib.pathlib import relative_to_or_none
from di_effect_foundation.stdlib.pathlib import unlink_missing_ok

# ============================================================================
# Tests
# ============================================================================


def test_relative_to_or_none_returns_relative_path(tmp_path: Path) -> None:
    root = (tmp_path / 'root').resolve()
    child = root / 'child'
    child.mkdir(parents=True)

    assert relative_to_or_none(child, root) == Path('child')
    assert is_relative_to(child, root) is True


def test_relative_to_or_none_returns_none_for_unrelated_paths(tmp_path: Path) -> None:
    root = (tmp_path / 'root').resolve()
    other = (tmp_path / 'other').resolve()
    root.mkdir(parents=True)
    other.mkdir(parents=True)

    assert relative_to_or_none(other, root) is None
    assert is_relative_to(other, root) is False


def test_unlink_missing_ok_removes_existing_file(tmp_path: Path) -> None:
    path = tmp_path / 'demo.txt'
    path.write_text('value', encoding='utf-8')

    unlink_missing_ok(path)

    assert path.exists() is False


def test_unlink_missing_ok_ignores_missing_file(tmp_path: Path) -> None:
    path = tmp_path / 'missing.txt'

    unlink_missing_ok(path)

    assert path.exists() is False
