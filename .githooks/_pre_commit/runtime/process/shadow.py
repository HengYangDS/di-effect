"""Private pre-commit Docker shadow helpers."""

# ============================================================================
# Imports
# ============================================================================

import subprocess
from pathlib import Path
from typing import Dict
from typing import Optional
from typing import Sequence

import _hook.runtime.shadow as hook_shadow_module

from _pre_commit.runtime.process.retry import _PRE_COMMIT_INDEX_LOCK_RETRIES
from _pre_commit.runtime.process.retry import _PRE_COMMIT_INDEX_LOCK_RETRY_BASE_SECONDS
from _pre_commit.runtime.process.retry import _reap_stale_index_lock
from _pre_commit.runtime.process.retry import _run_with_index_lock_retry_operation
from _pre_commit.runtime.process.stream import _stream_command_runner

# ============================================================================
# Private Helpers
# ============================================================================


def _run_docker_shadow_operation(
    repo_root: Path,
    *,
    command: Sequence[str],
    service: str,
    sync_back: str,
    env: Optional[Dict[str, str]],
    shadow_root: Optional[str],
    reuse_shadow_root: bool,
    refresh_shadow_root: bool,
) -> subprocess.CompletedProcess:
    """Run one docker-shadow command with the standard streamed result runner."""
    return hook_shadow_module._run_docker_shadow_result(
        repo_root,
        command=command,
        service=service,
        sync_back=sync_back,
        result_runner=_stream_command_runner,
        env=env,
        shadow_root=shadow_root,
        reuse_shadow_root=reuse_shadow_root,
        refresh_shadow_root=refresh_shadow_root,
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
        operation=lambda: _run_docker_shadow_operation(
            repo_root,
            command=command,
            service=service,
            sync_back=sync_back,
            env=env,
            shadow_root=shadow_root,
            reuse_shadow_root=reuse_shadow_root,
            refresh_shadow_root=refresh_shadow_root,
        ),
        preview_command=command,
        repo_root=repo_root,
        retries=_PRE_COMMIT_INDEX_LOCK_RETRIES,
        retry_base_seconds=_PRE_COMMIT_INDEX_LOCK_RETRY_BASE_SECONDS,
        reap_stale_index_lock=_reap_stale_index_lock,
    )
