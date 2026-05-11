"""Contract test for governed entrypoint bootstrap."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.entrypoint_bootstrap import (
    collect_entrypoint_bootstrap_issues,
)
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_governed_script_entrypoints_keep_bootstrap_contracts() -> None:
    assert collect_entrypoint_bootstrap_issues(repository_root()) == []
