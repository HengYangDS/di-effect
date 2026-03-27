"""System utilities.

Responsibility: Provide system-level helpers with optional file locking.
Usage: Use for filesystem locks or system checks.
Boundary: No OS configuration management.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_core.optional.core import optional

# ============================================================================
# Dependency Guard
# ============================================================================

_FILELOCK = optional('filelock')

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'file_lock',
]

# ============================================================================
# Public API
# ============================================================================


def file_lock(path: str, timeout: Optional[float] = None) -> object:
    """Return a file lock instance (requires filelock).

    Args:
        path (str): Filesystem path used as the lock target.
        timeout (Optional[float]): Optional timeout in seconds for acquiring the lock.

    Returns:
        object: File lock instance provided by the optional filelock dependency.
    """
    filelock = _FILELOCK.require('file_lock')
    if timeout is None:
        return filelock.FileLock(path)
    return filelock.FileLock(path, timeout=timeout)
