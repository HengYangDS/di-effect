"""Contract test for tooling core-authority governance closure."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.policy.checks.surfaces.governance.authority.tooling_core import (
    collect_tooling_core_authority_issues,
)
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_repo_surfaces_keep_tooling_core_authority_contract() -> None:
    assert collect_tooling_core_authority_issues(repository_root()) == []
