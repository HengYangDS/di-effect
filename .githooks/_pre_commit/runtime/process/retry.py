"""Private pre-commit retry helpers."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
import sys
import time
from pathlib import Path
from typing import Callable
from typing import List
from typing import Optional
from typing import Sequence

import _hook.runtime.locking as hook_locking_module

from _pre_commit.runtime.process.stream import _completed_process
from _pre_commit.runtime.process.stream import _stream_command_runner

# ============================================================================
# Types and Constants
# ============================================================================

_PRE_COMMIT_INDEX_LOCK_RETRIES = 6
_PRE_COMMIT_INDEX_LOCK_RETRY_BASE_SECONDS = 1.0
_PRE_COMMIT_INDEX_LOCK_STALE_SECONDS = 120.0

# ============================================================================
# Private Helpers
# ============================================================================


def _reap_stale_index_lock(repo_root: Path) -> bool:
    """Remove stale index.lock when no git process is running."""
    return hook_locking_module._reap_stale_index_lock(
        root=repo_root,
        stale_seconds=_PRE_COMMIT_INDEX_LOCK_STALE_SECONDS,
        hook_label='pre-commit',
    )


def _is_index_lock_conflict(result: subprocess.CompletedProcess) -> bool:
    """Return whether command output indicates git index lock contention."""
    combined = f'{result.stdout or ""}\n{result.stderr or ""}'.lower()
    return (
        'index.lock' in combined
        and 'unable to create' in combined
        and 'another git process seems to be running' in combined
    )


def _emit_index_lock_retry_warning(*, backoff: float, attempt: int, retries: int) -> None:
    """Emit one bounded retry warning for git index-lock contention."""
    sys.stderr.write(
        'WARN: pre-commit encountered git index.lock contention; '
        f'retrying in {backoff:.1f}s ({attempt}/{retries}).\n'
    )


def _run_with_index_lock_retry_operation(
    *,
    operation: Callable[[], subprocess.CompletedProcess],
    preview_command: Sequence[str],
    retries: int,
    retry_base_seconds: float,
    reap_stale_index_lock: Callable[[Path], bool],
    repo_root: Path,
) -> subprocess.CompletedProcess:
    """Run one completed-process operation with bounded index-lock retries."""
    last_result = _completed_process(preview_command, return_code=1, lines=[])
    for attempt in range(1, retries + 1):
        result = operation()
        last_result = result
        if result.returncode == 0 or not _is_index_lock_conflict(result):
            return result
        if attempt == retries:
            return result
        reap_stale_index_lock(repo_root)
        backoff = retry_base_seconds * attempt
        _emit_index_lock_retry_warning(
            backoff=backoff,
            attempt=attempt,
            retries=retries,
        )
        time.sleep(backoff)
    return last_result


def _run_with_index_lock_retry_result(
    command: List[str],
    *,
    repo_root: Path,
    env: Optional[dict] = None,
) -> subprocess.CompletedProcess:
    """Run command with bounded retries and return the final completed process."""
    return _run_with_index_lock_retry_operation(
        operation=lambda: _stream_command_runner(command, cwd=repo_root, env=env),
        preview_command=command,
        retries=_PRE_COMMIT_INDEX_LOCK_RETRIES,
        retry_base_seconds=_PRE_COMMIT_INDEX_LOCK_RETRY_BASE_SECONDS,
        reap_stale_index_lock=_reap_stale_index_lock,
        repo_root=repo_root,
    )


def _run_with_index_lock_retry(
    command: List[str],
    *,
    repo_root: Path,
    env: Optional[dict] = None,
) -> int:
    """Run command with bounded retries for transient git index lock conflicts."""
    return int(
        _run_with_index_lock_retry_result(
            command,
            repo_root=repo_root,
            env=env,
        ).returncode
    )
