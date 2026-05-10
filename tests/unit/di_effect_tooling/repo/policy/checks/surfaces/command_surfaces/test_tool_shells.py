"""Tests for tool shell surface policy."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.tool_shells import (
    collect_tool_shell_surface_issues,
)
from tests._factories import repository_root

# ============================================================================
# Tests
# ============================================================================


def test_tool_shell_surface_policy_accepts_current_projection_set() -> None:
    root = repository_root()
    assert collect_tool_shell_surface_issues(root) == []
