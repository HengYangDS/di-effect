"""Hook-safe repo hook-settings surface loader."""

# ============================================================================
# Imports
# ============================================================================

from types import ModuleType

import _hook.repo.loading as repo_loading

# ============================================================================
# Types and Constants
# ============================================================================

_HOOK_SETTINGS_MODULES = {
    'hints': 'di_effect_tooling.repo.hooks.settings.hints',
    'model': 'di_effect_tooling.repo.hooks.settings.model',
    'pre_commit': 'di_effect_tooling.repo.hooks.settings.pre_commit',
    'pre_push': 'di_effect_tooling.repo.hooks.settings.pre_push',
    'reading': 'di_effect_tooling.repo.hooks.settings.reading',
    'runtime': 'di_effect_tooling.repo.hooks.settings.runtime',
}

# ============================================================================
# Public API
# ============================================================================


def load_repo_hook_settings_module(surface: str) -> ModuleType:
    """Return one current-worktree canonical hook settings owner module."""
    key = str(surface or '').strip().lower().replace('-', '_')
    import_name = _HOOK_SETTINGS_MODULES.get(key)
    if not import_name:
        message = f'unknown hook settings surface: {surface}'
        raise KeyError(message)
    return repo_loading._load_repo_file_module(
        module_name=f'_hook_repo_hook_settings_{key}',
        import_name=import_name,
    )
