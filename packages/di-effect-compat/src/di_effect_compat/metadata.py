"""importlib.metadata compatibility helpers (Python 3.6+).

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

# entry_points must accept parameters; otherwise fall back to the backport.
_use_stdlib = False
try:
    from importlib import metadata as _metadata
    from importlib.metadata import PackageNotFoundError as _PackageNotFoundError
    from importlib.metadata import entry_points as _entry_points
except ImportError:
    _use_stdlib = False
else:
    try:
        _use_stdlib = bool(signature(_entry_points).parameters)
    except (TypeError, ValueError):
        _use_stdlib = False

if _use_stdlib:
    metadata = _metadata
    PackageNotFoundError = _PackageNotFoundError
    entry_points = _entry_points
else:
    import importlib_metadata as metadata
    from importlib_metadata import PackageNotFoundError
    from importlib_metadata import entry_points
