"""importlib.resources compatibility helpers to avoid version checks
at call sites (Python 3.6+).

Usage:
    from di_effect_compat.resources import files

Example:
    >>> data = files('pkg').joinpath('data.json').read_text()
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resources',
    'files',
]

# ============================================================================
# Public API
# ============================================================================

try:
    from importlib import resources  # type: ignore[import-not-found]
    from importlib.resources import files  # type: ignore[import-not-found]
except (ImportError, AttributeError):
    import importlib_resources as resources  # type: ignore[no-redef]
    from importlib_resources import files  # type: ignore[no-redef]
