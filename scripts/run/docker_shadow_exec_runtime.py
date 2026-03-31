"""Runtime helpers for Docker shadow execution.

Responsibility: execute container-local Docker shadow lifecycles behind the CLI.
Usage: imported by `scripts.run.run_docker_shadow_exec` and unit tests covering local shadow behavior.
Boundary: container-local orchestration only; shared parsing and process helpers live in `docker_shadow_exec_shared`.
"""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import os
import shutil
from pathlib import Path
from typing import Dict
from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_tooling.repo.pythonpath import build_pythonpath
from di_effect_tooling.repo.root import repo_root
from scripts.run import docker_shadow_exec_shared as shadow_shared
from scripts.run import docker_shadow_materialization
from scripts.run import docker_shadow_state
from scripts.run import docker_shadow_transfer

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Helpers
# ============================================================================


def _reset_shadow_root_local(path: Path) -> None:
    """Remove and recreate one local shadow root."""
    _remove_shadow_root_local(path)
    path.mkdir(parents=True, exist_ok=True)


def _remove_shadow_root_local(path: Path) -> None:
    """Remove one local shadow root when it exists."""
    with contextlib.suppress(FileNotFoundError):
        shutil.rmtree(str(path))


def _materialize_shadow_local(source_root: Path, shadow_root: Path, env: Dict[str, str]) -> None:
    """Materialize the selected repo snapshot into one local shadow root."""
    docker_shadow_materialization._materialize_shadow_local(
        source_root,
        shadow_root,
        env,
        reset_shadow_root_fn=_reset_shadow_root_local,
        run_git_capture_bytes_fn=shadow_shared._run_git_capture_bytes,
        run_git_null_lines_fn=shadow_shared._run_git_null_lines,
    )


def _shadow_command_env_local(
    base_env: Dict[str, str],
    shadow_root: Path,
) -> Dict[str, str]:
    """Build the environment for one container-local shadow command."""
    return shadow_shared._shadow_command_env(
        base_env,
        str(shadow_root),
        pythonpath=build_pythonpath(shadow_root),
    )


def _run_shadow_command_local(
    *,
    shadow_root: Path,
    command: Sequence[str],
    env: Dict[str, str],
) -> int:
    """Run one shadowed repo command from inside the gate container."""
    command_env = dict(os.environ)
    command_env.update(_shadow_command_env_local(env, shadow_root))
    result = shadow_shared._run_process(
        list(command),
        cwd=shadow_root,
        env=command_env,
    )
    return int(result.returncode)


def _collect_shadow_worktree_delta_local(
    shadow_root: Path,
) -> Tuple[List[str], List[str], List[str]]:
    """Return modified, deleted, and untracked shadow paths."""
    payload = shadow_shared._run_git_capture_bytes(
        shadow_root,
        ['status', '--porcelain=v1', '-z', '--untracked-files=all'],
    )
    return docker_shadow_materialization._parse_shadow_worktree_delta_status(payload)


def _sync_back_worktree_local(source_root: Path, shadow_root: Path) -> None:
    """Copy shadow worktree edits back to the container-local source repo."""
    modified, deleted, untracked = _collect_shadow_worktree_delta_local(shadow_root)
    deleted_set = set(deleted)
    copy_paths = [path for path in [*modified, *untracked] if path not in deleted_set]
    docker_shadow_transfer._copy_shadow_paths_back_local(
        source_root,
        shadow_root,
        copy_paths,
    )
    docker_shadow_transfer._delete_host_paths(source_root, deleted)


def _ensure_shadow_local_ready(
    source_root: Path,
    *,
    shadow_root: Path,
    env: Dict[str, str],
    reuse_shadow_root: bool,
    refresh_shadow_root: bool,
) -> None:
    """Ensure one container-local shadow root is ready for execution."""
    if reuse_shadow_root:
        return
    if refresh_shadow_root:
        try:
            if docker_shadow_materialization._refresh_shadow_local(
                source_root,
                shadow_root,
                env,
                run_git_capture_bytes_fn=shadow_shared._run_git_capture_bytes,
            ):
                return
        except (OSError, RuntimeError):
            docker_shadow_state._delete_shadow_state(
                source_root,
                shadow_root=str(shadow_root),
            )
    _materialize_shadow_local(source_root, shadow_root, env)


def _run_container(parsed) -> int:
    """Execute one container-local shadow run from an existing docker gate shell."""
    source_root = repo_root()
    shadow_root_raw, ephemeral = shadow_shared._resolve_shadow_root(str(parsed.shadow_root))
    shadow_root = Path(shadow_root_raw)
    env = shadow_shared._parse_env_entries(parsed.env_entries)
    reuse_shadow_root = bool(getattr(parsed, 'reuse_shadow_root', False))
    refresh_shadow_root = bool(getattr(parsed, 'refresh_shadow_root', False))
    if parsed.cleanup_only:
        _remove_shadow_root_local(shadow_root)
        shadow_shared._delete_shadow_state(
            source_root,
            shadow_root=str(shadow_root),
            ephemeral=ephemeral,
        )
        return 0
    try:
        if parsed.prepare_only:
            _materialize_shadow_local(source_root, shadow_root, env)
            shadow_shared._store_shadow_state(
                source_root,
                shadow_root=str(shadow_root),
                ephemeral=ephemeral,
            )
            return 0
        _ensure_shadow_local_ready(
            source_root,
            shadow_root=shadow_root,
            env=env,
            reuse_shadow_root=reuse_shadow_root,
            refresh_shadow_root=refresh_shadow_root,
        )
        code = _run_shadow_command_local(
            shadow_root=shadow_root,
            command=parsed.command,
            env=env,
        )
        if parsed.sync_back == shadow_shared._SYNC_BACK_WORKTREE:
            _sync_back_worktree_local(source_root, shadow_root)
        if code == 0:
            shadow_shared._store_shadow_state(
                source_root,
                shadow_root=str(shadow_root),
                ephemeral=ephemeral,
            )
        else:
            shadow_shared._delete_shadow_state(
                source_root,
                shadow_root=str(shadow_root),
                ephemeral=ephemeral,
            )
        return int(code)
    except Exception:
        shadow_shared._delete_shadow_state(
            source_root,
            shadow_root=str(shadow_root),
            ephemeral=ephemeral,
        )
        raise
    finally:
        if ephemeral and not parsed.prepare_only and not reuse_shadow_root:
            _remove_shadow_root_local(shadow_root)
