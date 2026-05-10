"""Contract test for governance-fact access policy closure."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.policy.checks.surfaces.governance.access.facts import (
    collect_governance_fact_access_issues,
)
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_repo_surfaces_keep_governance_fact_access_contract() -> None:
    assert collect_governance_fact_access_issues(repository_root()) == []
