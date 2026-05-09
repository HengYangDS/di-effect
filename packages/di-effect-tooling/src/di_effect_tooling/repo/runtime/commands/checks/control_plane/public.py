"""Control-plane-check command builders.

Responsibility: build normalized public control-plane-check commands from the command-plane registry.
Usage: import from policy planners, hooks, and workflow helpers that need stable control-plane-check
invocations.
Boundary: argv construction only; execution and orchestration stay elsewhere.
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


def build_control_plane_check_command(
    command_name: str,
    *args: str,
    python_executable: str = sys.executable,
    bootstrap_safe: bool = False,
) -> Command:
    """Build one canonical public control-plane-check command."""
    return build_required_prefixed_command_plane_tool_command(
        'control-plane.check',
        command_name,
        *args,
        python_executable=python_executable,
        bootstrap_safe=bootstrap_safe,
    )
