"""Hook runtime settings accessors.

Responsibility: expose runtime execution-mode decisions for repo hooks.
Usage: imported by CI helpers and hook bootstraps.
Boundary: runtime mode only; pre-commit and pre-push stage accessors live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_tooling.repo.hooks.settings.reading import read_hook_settings

# ============================================================================
# Public API
# ============================================================================


def hook_runtime_uses_host() -> bool:
    """Return whether hook execution is explicitly forced onto the host."""
    return read_hook_settings().runtime == 'host'


def hook_runtime_forces_docker() -> bool:
    """Return whether hook execution is explicitly forced through Docker."""
    return read_hook_settings().runtime == 'docker'
