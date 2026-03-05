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
    try:
        import importlib_metadata as metadata  # type: ignore[no-redef]
        from importlib_metadata import PackageNotFoundError  # type: ignore[no-redef]
        from importlib_metadata import entry_points  # type: ignore[no-redef]
    except ImportError as exc:
        raise ImportError('importlib-metadata is required on Python < 3.10') from exc

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'metadata',
    'entry_points',
    'PackageNotFoundError',
]
