"""Distribution metadata compatibility helpers.

Responsibility: Provide distribution metadata access so tooling stays portable.
Usage: Use when reading package metadata for tooling.
Boundary: No network or installation operations.
"""

# ============================================================================
# Imports
# ============================================================================

from inspect import signature

from di_effect_compat.typing.dynamic import as_dynamic

# ============================================================================
# Types and Constants
# ============================================================================

try:
    _stdlib_package = as_dynamic(__import__('importlib', fromlist=('metadata',)))
    _stdlib_metadata = as_dynamic(_stdlib_package.metadata)

    if not signature(_stdlib_metadata.entry_points).parameters:
        raise ImportError('entry_points lacks parameter support')
    metadata = _stdlib_metadata
except (ImportError, AttributeError, ValueError, TypeError):
    try:
        _backport_metadata = as_dynamic(__import__('importlib_metadata'))
    except ImportError as exc:
        raise ImportError('importlib-metadata is required on Python < 3.10') from exc
    metadata = _backport_metadata

# ============================================================================
# Public API
# ============================================================================

PackageNotFoundError = metadata.PackageNotFoundError
entry_points = metadata.entry_points
