"""importlib.metadata compatibility helpers to avoid version checks
at call sites (Python 3.6+).

Usage:
    from di_effect_compat.metadata import metadata
    from di_effect_compat.metadata import entry_points

Example:
    >>> eps = entry_points()
"""

# ============================================================================
# Imports
# ============================================================================

from inspect import signature

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'metadata',
    'entry_points',
    'PackageNotFoundError',
]

# ============================================================================
# Public API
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
