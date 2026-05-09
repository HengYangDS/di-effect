"""Hook-safe repo Docker surface loaders."""

# ============================================================================
# Imports
# ============================================================================

import importlib
from pathlib import Path
from types import ModuleType

import _hook.repo.loading as repo_loading

# ============================================================================
# Types and Constants
# ============================================================================

_DOCKER_SHADOW_HOST_MODULE_NAME = 'di_effect_tooling.repo.autonomy.runtime.docker.shadow.host'
_SHADOW_ENV_MODULE_NAME = 'di_effect_tooling.repo.autonomy.runtime.docker.shadow_env'
_AUTONOMY_DEFAULTS_MODULE_NAME = 'di_effect_tooling.repo.tool_stack.defaults'
AUTONOMY_COMPOSE_PROJECT_NAME: str
AUTONOMY_COMPOSE_RELATIVE: Path

# ============================================================================
# Public API
# ============================================================================


def load_docker_shadow_host_module() -> ModuleType:
    """Load the canonical docker-shadow host runtime module."""
    return repo_loading._import_repo_module(_DOCKER_SHADOW_HOST_MODULE_NAME)


def load_shadow_env_module() -> ModuleType:
    """Return the current-worktree canonical Docker shadow env helper module."""
    return repo_loading._load_repo_file_module(
        module_name='_hook_repo_shadow_env',
        import_name=_SHADOW_ENV_MODULE_NAME,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _load_autonomy_defaults_module() -> ModuleType:
    """Load tracked autonomy defaults."""
    with repo_loading._repo_import_scope(repo_loading._REPO_ROOT):
        return importlib.import_module(_AUTONOMY_DEFAULTS_MODULE_NAME)


# ============================================================================
# Module State
# ============================================================================

_AUTONOMY_DEFAULTS = _load_autonomy_defaults_module()
AUTONOMY_COMPOSE_PROJECT_NAME = str(_AUTONOMY_DEFAULTS.AUTONOMY_COMPOSE_PROJECT_NAME)
AUTONOMY_COMPOSE_RELATIVE = Path(str(_AUTONOMY_DEFAULTS.AUTONOMY_COMPOSE_REL))
