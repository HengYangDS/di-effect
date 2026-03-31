"""Lock helpers for IDE settings sync.

Responsibility: Serialize sync/check runs for PyCharm settings within one checkout.
Usage: Import `_ide_sync_lock` from `scripts.sync.sync_ide_settings`.
Boundary: Local lockfile coordination only; no XML or IDE settings mutation logic.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import time
from contextlib import contextmanager
from contextlib import suppress
from pathlib import Path

from di_effect_tooling.cli.output import emit_line

# ============================================================================
# Types and Constants
# ============================================================================

_SYNC_LOCK_RELATIVE = Path('var/tmp/ide-settings-sync.lock')
_SYNC_LOCK_TIMEOUT_SECONDS = 30.0
_SYNC_LOCK_POLL_SECONDS = 0.2
_SYNC_LOCK_STALE_SECONDS = 300.0

# ============================================================================
# Helpers
# ============================================================================


def _sync_lock_message(lock_path: Path) -> str:
    """Return the lock contention message."""
    return (
        'IDE settings sync is already running; wait for the active sync/check to finish. '
        'If no sync is active, remove stale lock {0}.'.format(lock_path)
    )


def _remove_stale_sync_lock(lock_path: Path) -> bool:
    """Remove a stale sync lock file when it is older than the safety window."""
    try:
        mtime = lock_path.stat().st_mtime
    except OSError:
        return False
    if time.time() - mtime < _SYNC_LOCK_STALE_SECONDS:
        return False
    try:
        lock_path.unlink()
    except FileNotFoundError:
        return True
    except OSError:
        return False
    emit_line(f'Removed stale IDE settings sync lock: {lock_path}')
    return True


@contextmanager
def _ide_sync_lock(root: Path):
    """Serialize IDE sync/apply/check calls within one repo."""
    lock_path = root / _SYNC_LOCK_RELATIVE
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + _SYNC_LOCK_TIMEOUT_SECONDS
    waiting = False
    while True:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if _remove_stale_sync_lock(lock_path):
                continue
            if time.time() >= deadline:
                raise RuntimeError(_sync_lock_message(lock_path)) from None
            if not waiting:
                emit_line('IDE settings sync lock busy; waiting for active sync/check to finish...')
                waiting = True
            time.sleep(_SYNC_LOCK_POLL_SECONDS)
            continue
        try:
            payload = 'pid={0}\nstarted_at={1}\n'.format(os.getpid(), int(time.time()))
            os.write(fd, payload.encode('utf-8'))
        except Exception:
            try:
                os.close(fd)
            finally:
                with suppress(OSError):
                    lock_path.unlink()
            raise
        else:
            os.close(fd)
        break
    try:
        yield
    finally:
        with suppress(FileNotFoundError):
            lock_path.unlink()
