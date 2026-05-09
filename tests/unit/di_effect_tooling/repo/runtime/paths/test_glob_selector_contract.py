"""Governance tests for repo-relative selector surfaces."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy.checks.surfaces.paths.glob_selectors import (
    collect_path_glob_selector_issues,
)
from di_effect_tooling.repo.runtime.paths.root import resolve_repo_root

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    return resolve_repo_root(Path(__file__))


# ============================================================================
# Tests
# ============================================================================


def test_repo_relative_selector_surfaces_follow_path_glob_selector_policy() -> None:
    assert collect_path_glob_selector_issues(_repo_root()) == []
