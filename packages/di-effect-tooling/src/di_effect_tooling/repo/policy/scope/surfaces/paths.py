"""Private helpers for policy-scope surface constants.

Responsibility: normalize shared repo-relative path helpers for sibling surface modules.
Usage: import within sibling modules under `policy.scope.surfaces` only.
Boundary: helper-only module; public scope contracts live in semantic sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.runtime.surface_registry.projection import surface_module_source_path

# ============================================================================
# Public API
# ============================================================================


def command_module_path(module: str) -> str:
    """Return the repo-relative source path for one package-owned command module token."""
    path = surface_module_source_path(module)
    if path:
        return path
    raise ValueError('command_module_path(...) requires a resolvable package command module token')
