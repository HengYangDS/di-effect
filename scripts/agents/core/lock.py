"""ACP-2 lock utilities."""

# ============================================================================
# Imports
# ============================================================================

import json
import os
import time
from contextlib import suppress
from pathlib import Path

from scripts.agents.core.time import _now_ts

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    '_FileLock',
]

# ============================================================================
# Config
# ============================================================================

LOCK_TTL_SECONDS = 30
LOCK_WAIT_SECONDS = 5
LOCK_POLL_SECONDS = 0.1

# ============================================================================
# Helpers
# ============================================================================


class _FileLock:
    def __init__(self, path: Path, timeout: int = LOCK_WAIT_SECONDS) -> None:
        self._path = path
        self._timeout = timeout
        self._acquired = False

    def __enter__(self):
        self.acquire()
        return self

    def __exit__(self, exc_type, exc, tb):
        self.release()

    def acquire(self) -> None:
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
                time.sleep(LOCK_POLL_SECONDS)
                continue
            with os.fdopen(fd, 'w', encoding='ascii') as handle:
                payload = {'pid': os.getpid(), 'ts': _now_ts()}
                handle.write(json.dumps(payload, ensure_ascii=True) + '\n')
            self._acquired = True
            return

    def release(self) -> None:
        if not self._acquired:
            return
        with suppress(OSError):
            os.unlink(str(self._path))
        self._acquired = False


def _lock_is_stale(path: Path) -> bool:
    try:
        age = time.time() - path.stat().st_mtime
    except FileNotFoundError:
        return False
    return age > LOCK_TTL_SECONDS
