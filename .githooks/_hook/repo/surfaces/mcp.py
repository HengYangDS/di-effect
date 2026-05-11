"""Hook-safe repo MCP surface loaders."""

# ============================================================================
# Imports
# ============================================================================

from types import ModuleType

import _hook.repo.loading as repo_loading

# ============================================================================
# Types and Constants
# ============================================================================

_LOCAL_CLIENTS_MODULE_NAME = 'di_effect_tooling.mcp.runtime.configuration.projections.local_clients'

# ============================================================================
# Private Helpers
# ============================================================================


def _load_repo_local_mcp_clients_module() -> ModuleType:
    """Return the current-worktree repo-local MCP client module."""
    return repo_loading._import_repo_module(_LOCAL_CLIENTS_MODULE_NAME)
