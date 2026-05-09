"""Tests for tool shell surface policy."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path

from di_effect_tooling.repo.policy.checks.surfaces.command_surfaces.tool_shells import (
    collect_tool_shell_surface_issues,
)

# ============================================================================
# Tests
# ============================================================================


def test_tool_shell_surface_policy_accepts_current_projection_set() -> None:
    root = Path(__file__).resolve().parents[8]
    assert collect_tool_shell_surface_issues(root) == []
