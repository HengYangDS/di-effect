"""Repository surface-registry projection helpers.

Responsibility: normalize canonical executable surface source paths.
Usage: import from CLI, policy, and inventory code that needs source-path normalization behavior.
Boundary: pure path normalization only; command-plane registry ownership lives in `catalog`.
"""

# ============================================================================
# Imports
# ============================================================================

from .module_paths import surface_module_source_path

# ============================================================================
# Public API
# ============================================================================


def canonical_surface_module_source_path(module: str) -> str:
    """Return the canonical source path for one module token when resolvable."""
    source_path = surface_module_source_path(module)
    if not source_path:
        return ''
    return canonical_surface_source_path(source_path)


def canonical_surface_source_path(path: str) -> str:
    """Return the canonical source path for one source token."""
    token = str(path or '').strip().replace('\\', '/')
    if not token:
        return ''
    return token
