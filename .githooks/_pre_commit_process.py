#!/usr/bin/env python
"""Private pre-commit process helpers.

Responsibility: centralize streamed subprocess execution, git-index retries, and direct Docker shadow invocation.
Usage: imported only by the sibling pre-commit entrypoint.
Boundary: hook-local process orchestration only; no repo-global policy discovery.
"""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from _docker_gate import _cleanup_docker_shadow as _shared_cleanup_docker_shadow
from _docker_gate import _prepare_docker_shadow as _shared_prepare_docker_shadow
from _docker_gate import _run_docker_shadow_result as _shared_run_docker_shadow_result
from _git_locking import reap_stale_index_lock as _shared_reap_stale_index_lock
from _hook_env import _env_float
from _pre_commit_runtime import _completed_process as _completed_process_impl
from _pre_commit_runtime import _is_windows_argv_limit_error as _is_windows_argv_limit_error_impl
from _pre_commit_runtime import (
    _run_with_index_lock_retry_operation as _run_with_index_lock_retry_operation_impl,
)
from _pre_commit_runtime import (
    _run_with_index_lock_retry_result as _run_with_index_lock_retry_result_impl,
)
from _pre_commit_runtime import (
    _stream_command_with_heartbeat as _stream_command_with_heartbeat_impl,
)

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

PRE_COMMIT_INDEX_LOCK_RETRIES = 6
PRE_COMMIT_INDEX_LOCK_RETRY_BASE_SECONDS = 1.0
PRE_COMMIT_INDEX_LOCK_STALE_SECONDS = 120.0
WINDOWS_ARGV_TOO_LONG_WINERROR = 206
PRE_COMMIT_OUTPUT_HEARTBEAT_SECONDS_ENV = 'DI_EFFECT_PRE_COMMIT_OUTPUT_HEARTBEAT_SECONDS'
PRE_COMMIT_OUTPUT_HEARTBEAT_SECONDS_DEFAULT = 20.0
PRE_COMMIT_COMMAND_TIMEOUT_SECONDS_ENV = 'DI_EFFECT_PRE_COMMIT_COMMAND_TIMEOUT_SECONDS'
PRE_COMMIT_COMMAND_TIMEOUT_SECONDS_DEFAULT = 0.0
PRE_COMMIT_COMMAND_TIMEOUT_EXIT_CODE = 124

# ============================================================================
# Private Helpers
# ============================================================================


def _reap_stale_index_lock(repo_root: Path) -> bool:
    """Remove stale index.lock when no git process is running."""
    return _shared_reap_stale_index_lock(
        root=repo_root,
        stale_seconds=PRE_COMMIT_INDEX_LOCK_STALE_SECONDS,
        hook_label='pre-commit',
    )


def _completed_process(
    command: Sequence[str],
    *,
    return_code: int,
    lines: Sequence[str],
) -> subprocess.CompletedProcess:
    """Build one completed-process object from streamed command output."""
    return _completed_process_impl(
        command,
        return_code=return_code,
        lines=lines,
    )


def _stream_command_runner(
    command: List[str],
    *,
    cwd: Path,
    env: Optional[Dict[str, str]] = None,
) -> subprocess.CompletedProcess:
    """Run one streamed command with the repo-standard heartbeat policy."""
    return _stream_command_with_heartbeat_impl(
        command,
        cwd=cwd,
        env=env,
        env_float=_env_float,
        heartbeat_env_name=PRE_COMMIT_OUTPUT_HEARTBEAT_SECONDS_ENV,
        heartbeat_default=PRE_COMMIT_OUTPUT_HEARTBEAT_SECONDS_DEFAULT,
        timeout_env_name=PRE_COMMIT_COMMAND_TIMEOUT_SECONDS_ENV,
        timeout_default=PRE_COMMIT_COMMAND_TIMEOUT_SECONDS_DEFAULT,
        timeout_exit_code=PRE_COMMIT_COMMAND_TIMEOUT_EXIT_CODE,
    )


def _run_with_index_lock_retry(
    command: List[str],
    *,
    repo_root: Path,
    env: Optional[Dict[str, str]] = None,
) -> int:
    """Run command with bounded retries for transient git index lock conflicts."""
    return int(
        _run_with_index_lock_retry_result(
            command,
            repo_root=repo_root,
            env=env,
        ).returncode
    )


def _run_with_index_lock_retry_result(
    command: List[str],
    *,
    repo_root: Path,
    env: Optional[Dict[str, str]] = None,
) -> subprocess.CompletedProcess:
    """Run command with bounded retries and return the final completed process."""
    return _run_with_index_lock_retry_result_impl(
        command,
        repo_root=repo_root,
        env=env,
        retries=PRE_COMMIT_INDEX_LOCK_RETRIES,
        retry_base_seconds=PRE_COMMIT_INDEX_LOCK_RETRY_BASE_SECONDS,
        stream_runner=_stream_command_runner,
        reap_stale_index_lock=_reap_stale_index_lock,
    )


def _run_with_index_lock_retry_operation(
    *,
    operation,
    preview_command: Sequence[str],
    repo_root: Path,
) -> subprocess.CompletedProcess:
    """Run one completed-process operation with bounded index-lock retries."""
    return _run_with_index_lock_retry_operation_impl(
        operation=operation,
        preview_command=preview_command,
        retries=PRE_COMMIT_INDEX_LOCK_RETRIES,
        retry_base_seconds=PRE_COMMIT_INDEX_LOCK_RETRY_BASE_SECONDS,
        reap_stale_index_lock=_reap_stale_index_lock,
        repo_root=repo_root,
    )


def _run_docker_shadow_result(
    repo_root: Path,
    *,
    command: Sequence[str],
    service: str,
    sync_back: str,
    env: Optional[Dict[str, str]] = None,
    shadow_root: Optional[str] = None,
    reuse_shadow_root: bool = False,
    refresh_shadow_root: bool = False,
) -> subprocess.CompletedProcess:
    """Run one Docker shadow command directly with streamed output and retries."""
    return _run_with_index_lock_retry_operation(
        operation=lambda: _shared_run_docker_shadow_result(
            repo_root,
            command=command,
            service=service,
            sync_back=sync_back,
            result_runner=_stream_command_runner,
            env=env,
            shadow_root=shadow_root,
            reuse_shadow_root=reuse_shadow_root,
            refresh_shadow_root=refresh_shadow_root,
        ),
        preview_command=command,
        repo_root=repo_root,
    )


def _prepare_docker_shadow(
    repo_root: Path,
    *,
    service: str,
    shadow_root: str,
    env: Optional[Dict[str, str]] = None,
) -> int:
    """Materialize one shared Docker shadow root directly for hook batching."""
    return _shared_prepare_docker_shadow(
        repo_root,
        service=service,
        shadow_root=shadow_root,
        env=env,
    )


def _cleanup_docker_shadow(
    repo_root: Path,
    *,
    service: str,
    shadow_root: str,
) -> int:
    """Remove one shared Docker shadow root directly for hook batching."""
    return _shared_cleanup_docker_shadow(
        repo_root,
        service=service,
        shadow_root=shadow_root,
    )


def _is_windows_argv_limit_error(exc: OSError) -> bool:
    """Return whether a Windows process launch failed because argv is too long."""
    return _is_windows_argv_limit_error_impl(
        exc,
        winerror_value=WINDOWS_ARGV_TOO_LONG_WINERROR,
    )
