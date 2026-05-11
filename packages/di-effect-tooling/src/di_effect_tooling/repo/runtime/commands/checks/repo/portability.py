"""Repo-portability check command builders.

Responsibility: build normalized repository portability-check commands.
Usage: import from policy planners and runtime helpers that need stable portability-check invocations.
Boundary: command vector construction only; no subprocess execution or workflow orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_prefixed_command_plane_tool_command,
)

# ============================================================================
# Types and Constants
# ============================================================================

Command = List[str]

# ============================================================================
# Public API
# ============================================================================


def build_repo_portability_check_command(command_name: str, *args: str) -> Command:
    """Build one canonical repo-portability check command."""
    return build_required_prefixed_command_plane_tool_command(
        'repo.check.portability',
        command_name,
        *args,
    )
