"""importlib.resources compatibility helpers (Python 3.6-3.13)."""

# ============================================================================
# Compatibility
# ============================================================================

try:
    from importlib import resources
    from importlib.resources import files
except (ImportError, AttributeError):
    import importlib_resources as resources
    from importlib_resources import files

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resources',
    'files',
]
