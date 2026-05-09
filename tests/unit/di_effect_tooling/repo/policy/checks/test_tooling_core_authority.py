"""Contract test for tooling core-authority governance closure."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy.checks.surfaces.governance.authority.tooling_core import (
    collect_tooling_core_authority_issues,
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


def test_repo_surfaces_keep_tooling_core_authority_contract() -> None:
    assert collect_tooling_core_authority_issues(_repo_root()) == []
