"""Governance tests for repo-relative selector surfaces."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.policy.checks.surfaces.paths.glob_selectors import (
    collect_path_glob_selector_issues,
)
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_repo_relative_selector_surfaces_follow_path_glob_selector_policy() -> None:
    assert collect_path_glob_selector_issues(repository_root()) == []
