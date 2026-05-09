"""Contract test for governed entrypoint bootstrap."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.entrypoint_bootstrap import (
    collect_entrypoint_bootstrap_issues,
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


def test_governed_script_entrypoints_keep_bootstrap_contracts() -> None:
    assert collect_entrypoint_bootstrap_issues(_repo_root()) == []
