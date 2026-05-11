"""Repo-runtime-check command builders.

Responsibility: build normalized repository runtime-check commands.
Usage: import from policy planners, rollout stages, and automation helpers that need stable
public runtime-check invocations.
Boundary: command vector construction only; no subprocess execution or workflow orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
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


def build_repo_runtime_check_command(
    command_name: str,
    *args: str,
    python_executable: str = sys.executable,
    bootstrap_safe: bool = False,
) -> Command:
    """Build one canonical repo-runtime-check command."""
    return build_required_prefixed_command_plane_tool_command(
        'repo.check.runtime',
        command_name,
        *args,
        python_executable=python_executable,
        bootstrap_safe=bootstrap_safe,
    )
