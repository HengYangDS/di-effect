"""Hook-safe repo command-plane surface helpers."""

# ============================================================================
# Imports
# ============================================================================

from types import ModuleType
from typing import List

import _hook.repo.loading as repo_loading

# ============================================================================
# Types and Constants
# ============================================================================

_COMMAND_PLANE_COMMANDS_MODULE_NAME = (
    'di_effect_tooling.repo.runtime.command_plane_registry.execution.commands'
)

# ============================================================================
# Private Helpers
# ============================================================================


def _load_repo_command_plane_commands_module() -> ModuleType:
    """Return the current-worktree canonical command-plane command module."""
    return repo_loading._import_repo_module(_COMMAND_PLANE_COMMANDS_MODULE_NAME)


def _build_public_tool_command(tool_id: str, *args: str) -> List[str]:
    """Return one public command-plane command for a registered tool."""
    command_module = _load_repo_command_plane_commands_module()
    return list(command_module.build_required_command_plane_tool_command(tool_id, *args))
