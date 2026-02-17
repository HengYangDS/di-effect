"""System helpers with optional filelock."""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional

from di_effect_core.optional import optional

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'file_lock',
]

# ============================================================================
# Types and Constants
# ============================================================================

_FILELOCK = optional('filelock')

# ============================================================================
# Public API
# ============================================================================


def file_lock(path: str, timeout: Optional[float] = None):
    """Return a file lock instance (requires filelock)."""
    filelock = _FILELOCK.require('file_lock')
    if timeout is None:
        return filelock.FileLock(path)
    return filelock.FileLock(path, timeout=timeout)
