"""Resource loading compatibility helpers.

Responsibility: Provide access to package resources so loading stays portable.
Usage: Use when reading packaged data files.
Boundary: No external storage or IO policy.
"""

# ============================================================================
# Dependency Guard
# ============================================================================

try:
    from importlib import resources  # type: ignore[import-not-found]
    from importlib.resources import files  # type: ignore[import-not-found]
except (ImportError, AttributeError):
    try:
        import importlib_resources as resources  # type: ignore[no-redef]
        from importlib_resources import files  # type: ignore[no-redef]
    except ImportError as exc:
        raise ImportError('importlib-resources is required on Python < 3.9') from exc

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resources',
    'files',
]
