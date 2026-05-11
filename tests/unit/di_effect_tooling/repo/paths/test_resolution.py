"""Tests for di_effect_tooling.repo.paths.resolution."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.paths.resolution import resolve_optional_repo_path
from di_effect_tooling.repo.paths.resolution import resolve_repo_path

# ============================================================================
# Tests
# ============================================================================


def test_resolve_repo_path_handles_relative_and_absolute(tmp_path: Path) -> None:
    relative = resolve_repo_path(tmp_path, 'docs/ssot')
    absolute = resolve_repo_path(tmp_path, str(tmp_path / 'docs' / 'ssot'))
    assert relative == absolute


def test_resolve_optional_repo_path_returns_none_for_blank_value(tmp_path: Path) -> None:
    assert resolve_optional_repo_path(tmp_path, '') is None
    assert resolve_optional_repo_path(tmp_path, '   ') is None


def test_resolve_optional_repo_path_resolves_relative_path(tmp_path: Path) -> None:
    resolved = resolve_optional_repo_path(tmp_path, 'var/reports')
    assert resolved == (tmp_path / 'var' / 'reports').resolve()
