"""Shared git-operation locking helpers for repository hooks."""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
import sys
import time
from contextlib import contextmanager
from contextlib import suppress
from pathlib import Path
from typing import Iterator
from typing import Optional
from typing import Sequence

from _hook.repo.loading import _load_stdlib_text_module

# ============================================================================
# Private Helpers
# ============================================================================


def _lock_owner_pid(lock_path: Path) -> Optional[int]:
    """Return lock owner PID parsed from one lock payload."""
    try:
        with _load_stdlib_text_module().open_text(lock_path) as handle:
            text = handle.read()
    except OSError:
        return None
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line.startswith('pid='):
            continue
        value = line.split('=', 1)[1].strip()
        try:
            pid = int(value)
        except ValueError:
            return None
        return pid if pid > 0 else None
    return None


def _run_text_command_output(command: Sequence[str]) -> Optional[str]:
    """Run one text command and return stripped stdout when it succeeds."""
    kwargs = {
        'stdout': subprocess.PIPE,
        'stderr': subprocess.PIPE,
        'universal_newlines': True,
    }
    result = subprocess.run(
        list(command),
        check=False,
        **kwargs,
    )
    if result.returncode != 0:
        return None
    return (result.stdout or '').strip()


def _tasklist_has_rows(output: Optional[str]) -> bool:
    """Return whether one tasklist query produced concrete rows."""
    token = str(output or '').strip().lower()
    return bool(token) and not token.startswith('info:')


def _windows_pid_is_alive(pid: int) -> Optional[bool]:
    """Return Windows process liveness when tasklist execution succeeds."""
    output = _run_text_command_output(['tasklist', '/FI', f'PID eq {pid}', '/FO', 'CSV', '/NH'])
    if output is None:
        return None
    if not _tasklist_has_rows(output):
        return False
    return f'"{pid}"' in output.lower()


def _posix_pid_is_alive(pid: int) -> bool:
    """Return POSIX process liveness via signal zero."""
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return True
    return True


def _pid_is_alive(pid: Optional[int]) -> bool:
    """Return whether one process identifier is currently alive."""
    if pid is None or pid <= 0:
        return False
    if os.name == 'nt':
        alive = _windows_pid_is_alive(pid)
        return True if alive is None else alive
    return _posix_pid_is_alive(pid)


def _is_lock_stale(lock_path: Path, *, stale_seconds: float) -> bool:
    """Return whether one lock age exceeds the configured stale threshold."""
    try:
        age = time.time() - lock_path.stat().st_mtime
    except FileNotFoundError:
        return False
    return age >= stale_seconds


def _can_reap_lock(lock_path: Path, *, stale_seconds: float) -> bool:
    """Return whether one lock can be safely reaped."""
    owner_pid = _lock_owner_pid(lock_path)
    if owner_pid is not None and not _pid_is_alive(owner_pid):
        return True
    return _is_lock_stale(lock_path, stale_seconds=stale_seconds)


def _windows_git_process_running() -> Optional[bool]:
    """Return Windows git-process state when tasklist execution succeeds."""
    output = _run_text_command_output(
        ['tasklist', '/FI', 'IMAGENAME eq git.exe', '/FO', 'CSV', '/NH']
    )
    if output is None:
        return None
    if not _tasklist_has_rows(output):
        return False
    return 'git.exe' in output.lower()


def _posix_git_process_running() -> Optional[bool]:
    """Return POSIX git-process state from ps output when available."""
    output = _run_text_command_output(['ps', '-A', '-o', 'comm='])
    if output is None:
        return None
    return any(line.strip() == 'git' for line in output.splitlines())


def _git_process_running() -> bool:
    """Return whether any git process is currently alive."""
    if os.name == 'nt':
        running = _windows_git_process_running()
        return True if running is None else running
    running = _posix_git_process_running()
    return True if running is None else running


def _reap_stale_index_lock(*, root: Path, stale_seconds: float, hook_label: str) -> bool:
    """Remove a stale ``.git/index.lock`` when no git process is alive."""
    lock_path = root / '.git' / 'index.lock'
    if not lock_path.exists() or not _is_lock_stale(lock_path, stale_seconds=stale_seconds):
        return False
    if _git_process_running():
        return False
    with suppress(OSError):
        lock_path.unlink()
    if not lock_path.exists():
        sys.stdout.write(f'[{hook_label}] reaped stale .git/index.lock\n')
        return True
    return False


def _try_acquire_lock_fd(lock_path: Path) -> Optional[int]:
    """Try to open one exclusive lock file and return the file descriptor when acquired."""
    try:
        return os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return None


def _write_lock_owner(fd: int) -> None:
    """Write the current process identifier into one newly acquired lock file."""
    with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as handle:
        handle.write(f'pid={os.getpid()}\n')


def _wait_for_lock_fd(
    lock_path: Path,
    *,
    stale_seconds: float,
    deadline: float,
) -> int:
    """Wait for one exclusive lock file descriptor or raise on timeout."""
    while True:
        fd = _try_acquire_lock_fd(lock_path)
        if fd is not None:
            return fd
        if _can_reap_lock(lock_path, stale_seconds=stale_seconds):
            with suppress(OSError):
                lock_path.unlink()
            continue
        if time.time() >= deadline:
            raise TimeoutError('git operations guard lock timeout') from None
        time.sleep(0.2)


@contextmanager
def _git_ops_guard(
    root: Path,
    *,
    guard_relative: Path,
    timeout_seconds: float,
    stale_seconds: float,
) -> Iterator[None]:
    """Serialize hook critical sections to avoid git index lock races."""
    lock_path = root / guard_relative
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    fd = _wait_for_lock_fd(
        lock_path,
        stale_seconds=stale_seconds,
        deadline=time.time() + timeout_seconds,
    )
    _write_lock_owner(fd)
    try:
        yield
    finally:
        with suppress(FileNotFoundError):
            lock_path.unlink()
