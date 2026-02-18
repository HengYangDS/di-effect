"""Package metadata compatibility helpers.

Responsibility: Provide distribution metadata access so tooling stays portable.
Usage: Use when reading package metadata for tooling.
Boundary: No network or installation operations.
"""

# ============================================================================
# Imports
# ============================================================================

from inspect import signature

# ============================================================================
# Dependency Guard
# ============================================================================

try:
    from importlib import metadata
    from importlib.metadata import PackageNotFoundError
    from importlib.metadata import entry_points

    if not signature(entry_points).parameters:
        raise ImportError('entry_points lacks parameter support')
except (ImportError, AttributeError, ValueError, TypeError):
    import importlib_metadata as metadata
    from importlib_metadata import PackageNotFoundError
    from importlib_metadata import entry_points

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'metadata',
    'entry_points',
    'PackageNotFoundError',
]
