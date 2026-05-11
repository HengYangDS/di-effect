"""System helpers.

Responsibility: Provide small system-facing helpers behind optional dependencies.
Usage: Use for filesystem locks or similar host-level primitives.
Boundary: No OS configuration management.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_stdlib.dependencies import stdlib_optional_dependency
from di_effect_stdlib.registry import DEPENDENCY_FILELOCK

# ============================================================================
# Types and Constants
# ============================================================================

_FILELOCK = stdlib_optional_dependency(DEPENDENCY_FILELOCK)

# ============================================================================
# Public API
# ============================================================================


def file_lock(path: str, timeout: Optional[float] = None) -> object:
    """Return a file lock instance (requires filelock)."""
    filelock = _FILELOCK.require('di_effect_stdlib.runtime.system.file_lock')
    if timeout is None:
        return filelock.FileLock(path)
    return filelock.FileLock(path, timeout=timeout)
