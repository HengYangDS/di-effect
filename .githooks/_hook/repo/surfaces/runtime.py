"""Hook-safe repo runtime surface loaders."""

# ============================================================================
# Imports
# ============================================================================

from types import ModuleType

import _hook.repo.loading as repo_loading

# ============================================================================
# Types and Constants
# ============================================================================

_CONTROL_PLANE_ENV_MODULE_NAME = 'di_effect_tooling.process.control_plane_env'
_CHANGED_SCOPE_FRONTLOADING_MODULE_NAME = (
    'di_effect_tooling.repo.runtime.changed_scope.frontloading'
)
_PYTHONPATH_MODULE_NAME = 'di_effect_tooling.repo.runtime.paths.pythonpath'
_WORKSPACE_BRANCH_CLEANUP_MODULE_NAME = 'di_effect_tooling.repo.workspace.branch_cleanup'

# ============================================================================
# Public API
# ============================================================================


def load_repo_control_plane_env_module() -> ModuleType:
    """Load the canonical repo control-plane transport env module."""
    return repo_loading._import_repo_module(_CONTROL_PLANE_ENV_MODULE_NAME)


def load_repo_changed_scope_frontloading_module() -> ModuleType:
    """Load the canonical repo changed-scope frontloading module."""
    return repo_loading._import_repo_module(_CHANGED_SCOPE_FRONTLOADING_MODULE_NAME)


def load_repo_pythonpath_module() -> ModuleType:
    """Load the canonical repo pythonpath runtime module."""
    return repo_loading._import_repo_module(_PYTHONPATH_MODULE_NAME)


def load_repo_workspace_branch_cleanup_module() -> ModuleType:
    """Load the canonical workspace branch-cleanup runtime module."""
    return repo_loading._import_repo_module(_WORKSPACE_BRANCH_CLEANUP_MODULE_NAME)
