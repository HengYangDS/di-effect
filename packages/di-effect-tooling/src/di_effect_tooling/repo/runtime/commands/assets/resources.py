"""Resource command builders.

Responsibility: build normalized public resource commands routed through the root CLI.
Usage: import from policy planners and runtime helpers that need stable resource command invocations.
Boundary: argv construction only; execution and command registration stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List

from di_effect_tooling.repo.runtime.command_plane_registry.model.constants import (
    COMMAND_PLANE_PUBLIC_ENTRYPOINT,
)

# ============================================================================
# Types and Constants
# ============================================================================

Command = List[str]

# ============================================================================
# Public API
# ============================================================================


def build_resources_command(
    command_name: str,
    *args: str,
    python_executable: str = '',
) -> Command:
    """Build one canonical public resource command."""
    _ = python_executable
    return [COMMAND_PLANE_PUBLIC_ENTRYPOINT, 'resources', command_name, *list(args)]
