"""tomllib compatibility helpers to avoid version checks (Python 3.6+).

Usage:
    from di_effect_compat.toml import tomllib

Example:
    >>> data = tomllib.loads('a = 1')
"""

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'tomllib',
]

# ============================================================================
# Public API
# ============================================================================

try:
    import tomllib
except ImportError:
    import tomli as tomllib
