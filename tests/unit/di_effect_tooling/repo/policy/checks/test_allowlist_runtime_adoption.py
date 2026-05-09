"""Contract test for shared allowlist-runtime adoption."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy.checks.surfaces.governance.migration.allowlist import (
    collect_allowlist_runtime_adoption_issues,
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


def test_path_keyed_allowlist_surfaces_use_shared_runtime() -> None:
    assert collect_allowlist_runtime_adoption_issues(_repo_root()) == []
