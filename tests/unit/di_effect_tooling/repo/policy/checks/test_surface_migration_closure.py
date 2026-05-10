"""Contract test for governed surface-migration closure."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.policy.checks.surfaces.governance.migration.closure import (
    collect_surface_migration_closure_issues,
)
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_repo_surfaces_keep_surface_migration_closure_contract() -> None:
    assert collect_surface_migration_closure_issues(repository_root()) == []
