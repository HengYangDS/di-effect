"""importlib.resources compatibility helpers (Python 3.6+).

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
    from importlib import resources
    from importlib.resources import files
except ImportError:
    import importlib_resources as resources
    from importlib_resources import files
