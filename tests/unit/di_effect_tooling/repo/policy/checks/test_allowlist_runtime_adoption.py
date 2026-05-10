"""Contract test for shared allowlist-runtime adoption."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.policy.checks.surfaces.governance.migration.allowlist import (
    collect_allowlist_runtime_adoption_issues,
)
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_path_keyed_allowlist_surfaces_use_shared_runtime() -> None:
    assert collect_allowlist_runtime_adoption_issues(repository_root()) == []
