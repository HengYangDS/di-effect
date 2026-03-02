"""Resource loading compatibility helpers.

Responsibility: Provide access to package resources so loading stays portable.
Usage: Use when reading packaged data files.
Boundary: No external storage or IO policy.
"""

# ============================================================================
# Dependency Guard
# ============================================================================

try:
    from importlib import resources as _stdlib_resources
    from importlib.resources import files

    _resources = _stdlib_resources
except (ImportError, AttributeError):
    try:
        import importlib_resources as _backport_resources
        from importlib_resources import files
    except ImportError as exc:
        raise ImportError('importlib-resources is required on Python < 3.9') from exc
    _resources = _backport_resources

resources = _resources

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resources',
    'files',
]
