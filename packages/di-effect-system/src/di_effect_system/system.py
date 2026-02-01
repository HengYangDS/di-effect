"""System helpers with optional filelock."""

from typing import Optional

from di_effect_core.optional import optional

FILELOCK = optional('filelock')


def file_lock(path: str, timeout: Optional[float] = None):
    """Return a file lock instance (requires filelock)."""
    filelock = FILELOCK.require('file_lock')
    if timeout is None:
        return filelock.FileLock(path)
    return filelock.FileLock(path, timeout=timeout)
