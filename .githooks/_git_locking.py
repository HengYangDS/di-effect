#!/usr/bin/env python
"""Shared git lock helpers for repository hooks.

Responsibility: coordinate lock ownership and stale-lock recovery for git-hook critical sections.
Usage: import from hook entrypoints that need serialized git mutations.
Boundary: performs only local process and filesystem checks; no network access.
"""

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

from _repo_env import load_stdlib_text_module

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'can_reap_lock',
    'git_ops_guard',
    'git_process_running',
    'is_lock_stale',
    'lock_owner_pid',
    'pid_is_alive',
    'reap_stale_index_lock',
]

# ============================================================================
# Public API
# ============================================================================


def lock_owner_pid(lock_path: Path) -> Optional[int]:
    """Return lock owner PID parsed from one lock payload."""
    try:
        with load_stdlib_text_module().open_text(lock_path) as handle:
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


def pid_is_alive(pid: Optional[int]) -> bool:
    """Return whether one process identifier is currently alive."""
    if pid is None or pid <= 0:
        return False
    if os.name == 'nt':
        result = subprocess.run(  # noqa: S603 - fixed Windows tasklist invocation
            ['tasklist', '/FI', 'PID eq {0}'.format(pid), '/FO', 'CSV', '/NH'],  # noqa: S607
            check=False,
            universal_newlines=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if result.returncode != 0:
            return True
        output = (result.stdout or '').strip().lower()
        if not output or output.startswith('info:'):
            return False
        return '"{0}"'.format(pid) in output
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return True
    return True


def is_lock_stale(lock_path: Path, *, stale_seconds: float) -> bool:
    """Return whether one lock age exceeds the configured stale threshold."""
    try:
        age = time.time() - lock_path.stat().st_mtime
    except FileNotFoundError:
        return False
    return age >= stale_seconds


def can_reap_lock(lock_path: Path, *, stale_seconds: float) -> bool:
    """Return whether one lock can be safely reaped."""
    owner_pid = lock_owner_pid(lock_path)
    if owner_pid is not None and not pid_is_alive(owner_pid):
        return True
    return is_lock_stale(lock_path, stale_seconds=stale_seconds)


def git_process_running() -> bool:
    """Return whether any git process is currently alive."""
    if os.name == 'nt':
        result = subprocess.run(
            ['tasklist', '/FI', 'IMAGENAME eq git.exe', '/FO', 'CSV', '/NH'],  # noqa: S607
            check=False,
            universal_newlines=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        if result.returncode != 0:
            return True
        output = (result.stdout or '').strip().lower()
        if not output or output.startswith('info:'):
            return False
        return 'git.exe' in output
    result = subprocess.run(
        ['ps', '-A', '-o', 'comm='],  # noqa: S607
        check=False,
        universal_newlines=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if result.returncode != 0:
        return True
    return any(line.strip() == 'git' for line in (result.stdout or '').splitlines())


def reap_stale_index_lock(*, root: Path, stale_seconds: float, hook_label: str) -> bool:
    """Remove a stale ``.git/index.lock`` when no git process is alive."""
    lock_path = root / '.git' / 'index.lock'
    if not lock_path.exists() or not is_lock_stale(lock_path, stale_seconds=stale_seconds):
        return False
    if git_process_running():
        return False
    with suppress(OSError):
        lock_path.unlink()
    if not lock_path.exists():
        sys.stdout.write('[{0}] reaped stale .git/index.lock\n'.format(hook_label))
        return True
    return False


@contextmanager
def git_ops_guard(
    *,
    root: Path,
    guard_relative: Path,
    timeout_seconds: float,
    stale_seconds: float,
) -> Iterator[None]:
    """Serialize hook critical sections to avoid git index lock races."""
    lock_path = root / guard_relative
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + timeout_seconds
    acquired = False
    while not acquired:
        try:
            fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            if can_reap_lock(lock_path, stale_seconds=stale_seconds):
                with suppress(OSError):
                    lock_path.unlink()
                continue
            if time.time() >= deadline:
                raise TimeoutError('git operations guard lock timeout') from None
            time.sleep(0.2)
            continue
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as handle:
            handle.write('pid={0}\n'.format(os.getpid()))
        acquired = True
    try:
        yield
    finally:
        with suppress(FileNotFoundError):
            lock_path.unlink()
