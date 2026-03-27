"""Resource loading compatibility helpers.

Responsibility: Provide access to package resources so loading stays portable.
Usage: Use when reading packaged data files.
Boundary: No external storage or IO policy.
"""

# ============================================================================
# Imports
# ============================================================================

from importlib import import_module
from typing import Any
from typing import cast

# ============================================================================
# Dependency Guard
# ============================================================================

try:
    stdlib_resources = cast(Any, import_module('importlib.resources'))
    resources = stdlib_resources
    files = stdlib_resources.files
except (ImportError, AttributeError):
    try:
        backport_resources = cast(Any, import_module('importlib_resources'))
    except ImportError as exc:
        raise ImportError('importlib-resources is required on Python < 3.9') from exc
    resources = backport_resources
    files = backport_resources.files

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'resources',
    'files',
]
