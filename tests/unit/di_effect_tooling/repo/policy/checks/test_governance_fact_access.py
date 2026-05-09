"""Contract test for governance-fact access policy closure."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy.checks.surfaces.governance.access.facts import (
    collect_governance_fact_access_issues,
)

# ============================================================================
# Private Helpers
# ============================================================================


def _repo_root() -> Path:
    """Return repository root by walking to the bootstrap marker."""
    path = Path(__file__).resolve()
    for parent in path.parents:
        if (parent / 'repo_path_bootstrap.py').is_file():
            return parent
    message = f'Unable to locate repo root from {path}'
    raise RuntimeError(message)


# ============================================================================
# Tests
# ============================================================================


def test_repo_surfaces_keep_governance_fact_access_contract() -> None:
    assert collect_governance_fact_access_issues(_repo_root()) == []
