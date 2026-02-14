"""importlib.resources compatibility helpers to avoid version checks
at call sites (Python 3.6+).

Usage:
    from di_effect_compat.resources import files

Example:
    >>> data = files('pkg').joinpath('data.json').read_text()
"""

# ============================================================================
# Imports
# ============================================================================

from typing import TYPE_CHECKING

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

if TYPE_CHECKING:
    from importlib import resources
    from importlib.resources import files
else:
    try:
        from importlib import resources
        from importlib.resources import files
    except (ImportError, AttributeError):
        import importlib_resources as resources
        from importlib_resources import files
