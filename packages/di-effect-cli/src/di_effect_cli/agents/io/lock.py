"""control-plane lock utilities.

Responsibility: Provide file-based locks for control-plane coordination state.
Usage: Use FileLock to guard event or git writes.
Boundary: Manages lock files only; no higher-level coordination.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import time
from contextlib import suppress
from pathlib import Path
from types import TracebackType
from typing import Optional
from typing import Type

from di_effect_cli.agents.core.time import now_ts
from di_effect_cli.agents.io.json import json_line

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'FileLock',
]

# ============================================================================
# Types and Constants
# ============================================================================

_LOCK_TTL_SECONDS = 30
_LOCK_WAIT_SECONDS = 5
_LOCK_POLL_SECONDS = 0.1

# ============================================================================
# Public API
# ============================================================================


class FileLock:
    """File-based lock with stale-lock cleanup."""

    def __init__(self, path: Path, timeout: int = _LOCK_WAIT_SECONDS) -> None:
        """Initialize the lock with a path and timeout.

        Args:
            path (Path): Lock file path.
            timeout (int): Timeout in seconds.
        """
        self._path = path
        self._timeout = timeout
        self._acquired = False

    def __enter__(self) -> 'FileLock':
        """Acquire the lock for context manager usage.

        Returns:
            FileLock: The acquired lock instance.
        """
        self.acquire()
        return self

    def __exit__(
        self,
        exc_type: Optional[Type[BaseException]],
        exc: Optional[BaseException],
        tb: Optional[TracebackType],
    ) -> None:
        """Release the lock for context manager usage.

        Args:
            exc_type (Optional[Type[BaseException]]): Exception type, if raised.
            exc (Optional[BaseException]): Exception instance, if raised.
            tb (Optional[TracebackType]): Exception traceback, if raised.
        """
        self.release()

    def acquire(self) -> None:
        """Acquire the lock, raising TimeoutError when it times out.

        Raises:
            TimeoutError: When the lock cannot be acquired in time.
        """
        deadline = time.time() + self._timeout
        while True:
            try:
                fd = os.open(str(self._path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                if time.time() > deadline:
                    raise TimeoutError('Lock timeout') from None
                if _lock_is_stale(self._path):
                    with suppress(OSError):
                        os.unlink(str(self._path))
                time.sleep(_LOCK_POLL_SECONDS)
                continue
            with os.fdopen(fd, 'w', encoding='ascii', newline='\n') as handle:
                payload = {'pid': os.getpid(), 'ts': now_ts()}
                handle.write(json_line(payload))
            self._acquired = True
            return

    def release(self) -> None:
        """Release the lock if currently held."""
        if not self._acquired:
            return
        with suppress(OSError):
            os.unlink(str(self._path))
        self._acquired = False


# ============================================================================
# Private Helpers
# ============================================================================


def _lock_is_stale(path: Path) -> bool:
    try:
        age = time.time() - path.stat().st_mtime
    except FileNotFoundError:
        return False
    return age > _LOCK_TTL_SECONDS

