"""Control-plane lock utilities.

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
from typing import Self

from di_effect_cli.control_plane.core.time import now_ts
from di_effect_cli.control_plane.io.json import json_line

# ============================================================================
# Types and Constants
# ============================================================================

_LOCK_TTL_SECONDS = 30

_LOCK_POLL_SECONDS = 0.1

# ============================================================================
# Definition Bindings
# ============================================================================

_LOCK_WAIT_SECONDS = 5

# ============================================================================
# Public API
# ============================================================================


class FileLock:
    """File-based lock with stale-lock cleanup."""

    def __init__(self, path: Path, timeout: int = _LOCK_WAIT_SECONDS) -> None:
        """Initialize the lock with a path and timeout."""
        self._path = path
        self._timeout = timeout
        self._acquired = False

    def __enter__(self) -> Self:
        """Acquire the lock for context manager usage."""
        self.acquire()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        """Release the lock for context manager usage."""
        self.release()

    def acquire(self) -> None:
        """Acquire the lock, raising TimeoutError when it times out."""
        deadline = time.time() + self._timeout
        while True:
            try:
                fd = os.open(str(self._path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                if time.time() > deadline:
                    raise TimeoutError('Lock timeout') from None
                if _lock_is_stale(self._path):
                    with suppress(OSError):
                        Path(str(self._path)).unlink()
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
            Path(str(self._path)).unlink()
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
