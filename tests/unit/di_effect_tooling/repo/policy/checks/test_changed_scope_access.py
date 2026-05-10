"""Contract test for changed-scope reader access policy closure."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.policy.checks.surfaces.governance.scope.access import (
    collect_changed_scope_access_issues,
)
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_repo_surfaces_keep_changed_scope_access_contract() -> None:
    assert collect_changed_scope_access_issues(repository_root()) == []
