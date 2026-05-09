"""Resource loading compatibility helpers.

Responsibility: Provide access to package resources so loading stays portable.
Usage: Use when reading packaged data files.
Boundary: No external storage or IO policy.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_compat.typing.dynamic import as_dynamic

# ============================================================================
# Types and Constants
# ============================================================================

try:
    _stdlib_package = as_dynamic(__import__('importlib', fromlist=('resources',)))
    _stdlib_resources = as_dynamic(_stdlib_package.resources)
    _stdlib_files = _stdlib_resources.files

    if not hasattr(_stdlib_resources, 'files'):
        raise AttributeError('importlib.resources.files is unavailable')
    resources = _stdlib_resources
    files = _stdlib_files
except (ImportError, AttributeError):
    try:
        _backport_resources = as_dynamic(__import__('importlib_resources'))
        _backport_files = _backport_resources.files
    except ImportError as exc:
        raise ImportError('importlib-resources is required on Python < 3.9') from exc
    resources = _backport_resources
    files = _backport_files
