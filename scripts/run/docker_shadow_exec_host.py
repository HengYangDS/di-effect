"""Host-side Docker shadow execution helpers.

Responsibility: materialize and execute host-initiated Docker shadow runs against the gate container.
Usage: imported by CLI and git-hook adapters that need direct host-side shadow execution.
Boundary: host Docker exec orchestration only; shared parsing and process helpers live in `docker_shadow_exec_shared`.
"""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import shlex
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.process.commands import decode_external_text
from di_effect_tooling.repo.docker_exec import build_host_exec_builder
from di_effect_tooling.repo.docker_exec import build_host_exec_command
from di_effect_tooling.repo.docker_exec import resolve_compose_service_container_id
from di_effect_tooling.repo.pythonpath import build_mapped_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.shadow_env import sanitize_shadow_env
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


def _build_host_request(
    *,
    service: str,
    shadow_root: Optional[str],
    sync_back: str,
    command: Sequence[str],
    prepare_only: bool = False,
    cleanup_only: bool = False,
    reuse_shadow_root: bool = False,
    refresh_shadow_root: bool = False,
):
    """Build and validate one direct host-side shadow request."""
    request = SimpleNamespace(
        service=str(service),
        shadow_root=str(shadow_root or shadow_shared._DEFAULT_SHADOW_ROOT),
        sync_back=shadow_shared._normalize_sync_back(sync_back),
        prepare_only=bool(prepare_only),
        cleanup_only=bool(cleanup_only),
        reuse_shadow_root=bool(reuse_shadow_root),
        refresh_shadow_root=bool(refresh_shadow_root),
        command=list(command),
    )
    shadow_shared._validate_parsed_modes(request)
    return request


def _resolve_gate_container_id(root: Path, service: str) -> str:
    """Resolve the running gate container id once for one host-side shadow run."""
    return resolve_compose_service_container_id(
        root=root,
        compose_base_command=shadow_shared._compose_base_command(root),
        service_name=service,
        project_name=shadow_shared.AUTONOMY_COMPOSE_PROJECT_NAME,
        run_capture=shadow_shared._run_capture,
    )


def _host_exec_command(
    root: Path,
    *,
    service: str,
    command: Sequence[str],
    env: Optional[Dict[str, str]] = None,
    container_id: str = '',
    stdin_open: bool = False,
    workdir: str = '',
) -> List[str]:
    """Build the fastest available host-side command for one gate container exec."""
    return build_host_exec_command(
        compose_base_command=shadow_shared._compose_base_command(root),
        service_name=service,
        command=command,
        env=env,
        container_id=container_id,
        stdin_open=stdin_open,
        workdir=workdir,
    )


def _reset_shadow_root_host(
    root: Path,
    service: str,
    shadow_root: str,
    *,
    container_id: str = '',
) -> None:
    """Remove and recreate one host-driven shadow root inside the gate container."""
    result = shadow_shared._run_process(
        _host_exec_command(
            root,
            service=service,
            container_id=container_id,
            command=[
                'sh',
                '-lc',
                'rm -rf {0} && mkdir -p {0}'.format(shlex.quote(str(shadow_root))),
            ],
        ),
        cwd=root,
    )
    if result.returncode != 0:
        message = 'Failed to reset docker shadow root: {0}'.format(shadow_root)
        raise RuntimeError(message)


def _remove_shadow_root_host(
    root: Path,
    service: str,
    shadow_root: str,
    *,
    container_id: str = '',
) -> None:
    """Remove one host-driven shadow root inside the gate container."""
    result = shadow_shared._run_process(
        _host_exec_command(
            root,
            service=service,
            container_id=container_id,
            command=['sh', '-lc', 'rm -rf {0}'.format(shlex.quote(str(shadow_root)))],
        ),
        cwd=root,
    )
    if result.returncode != 0:
        message = 'Failed to remove docker shadow root: {0}'.format(shadow_root)
        raise RuntimeError(message)


def _materialize_shadow_host(
    root: Path,
    service: str,
    shadow_root: str,
    env: Dict[str, str],
    *,
    container_id: str = '',
) -> str:
    """Materialize the selected repo snapshot into the running gate container."""
    return docker_shadow_materialization._materialize_shadow_host(
        root,
        service,
        shadow_root,
        env,
        reset_shadow_root_fn=lambda: _reset_shadow_root_host(
            root,
            service,
            shadow_root,
            **_container_call_kwargs(container_id),
        ),
        run_git_null_lines_fn=shadow_shared._run_git_null_lines,
        compose_base_command_fn=shadow_shared._compose_base_command,
        run_capture_fn=shadow_shared._run_capture,
        run_process_fn=shadow_shared._run_process,
        repo_root_in_container=shadow_shared._CONTAINER_REPO_ROOT,
        exec_command_builder=build_host_exec_builder(
            compose_base_command=shadow_shared._compose_base_command(root),
            service_name=service,
            container_id=container_id,
        ),
        container_id=container_id,
    )


def _refresh_shadow_host(
    root: Path,
    service: str,
    shadow_root: str,
    env: Dict[str, str],
    *,
    container_id: str = '',
) -> Optional[str]:
    """Refresh one existing docker shadow root when the source state allows it."""
    return docker_shadow_materialization._refresh_shadow_host(
        root,
        service,
        shadow_root,
        env,
        compose_base_command_fn=shadow_shared._compose_base_command,
        run_git_capture_bytes_fn=shadow_shared._run_git_capture_bytes,
        run_capture_fn=shadow_shared._run_capture,
        run_process_fn=shadow_shared._run_process,
        repo_root_in_container=shadow_shared._CONTAINER_REPO_ROOT,
        exec_command_builder=build_host_exec_builder(
            compose_base_command=shadow_shared._compose_base_command(root),
            service_name=service,
            container_id=container_id,
        ),
        container_id=container_id,
    )


def _shadow_command_env_host(
    root: Path,
    base_env: Dict[str, str],
    shadow_root: str,
) -> Dict[str, str]:
    """Build the environment for one host-driven shadow command."""
    return shadow_shared._shadow_command_env(
        base_env,
        shadow_root,
        pythonpath=build_mapped_pythonpath(root, shadow_root, pathsep=':'),
    )


def _container_call_kwargs(container_id: str) -> Dict[str, str]:
    """Return one optional container-id kwarg map for internal helper reuse."""
    return {'container_id': container_id} if container_id else {}


def _run_shadow_command_host(
    root: Path,
    *,
    service: str,
    shadow_root: str,
    command: Sequence[str],
    env: Dict[str, str],
    container_id: str = '',
) -> int:
    """Run one shadowed repo command through the gate container."""
    command_env = _shadow_command_env_host(root, env, shadow_root)
    result = shadow_shared._run_process(
        _host_exec_command(
            root,
            service=service,
            command=list(command),
            env=command_env,
            container_id=container_id,
            workdir=shadow_root,
        ),
        cwd=root,
    )
    return int(result.returncode)


def _run_shadow_command_host_result(
    root: Path,
    *,
    service: str,
    shadow_root: str,
    command: Sequence[str],
    env: Dict[str, str],
    container_id: str = '',
    result_runner: Optional[Callable[..., subprocess.CompletedProcess]] = None,
) -> subprocess.CompletedProcess:
    """Run one shadowed repo command and return a completed-process-style result."""
    command_env = _shadow_command_env_host(root, env, shadow_root)
    return shadow_shared._run_process_result(
        _host_exec_command(
            root,
            service=service,
            command=list(command),
            env=command_env,
            container_id=container_id,
            workdir=shadow_root,
        ),
        cwd=root,
        result_runner=result_runner,
    )


def _run_shadow_git_capture_bytes(
    root: Path,
    *,
    service: str,
    shadow_root: str,
    args: Sequence[str],
    container_id: str = '',
) -> bytes:
    """Run one git command inside the docker shadow repo and return binary stdout."""
    code, stdout, stderr = shadow_shared._run_capture(
        _host_exec_command(
            root,
            service=service,
            command=['git', *list(args)],
            container_id=container_id,
            workdir=shadow_root,
        ),
        cwd=root,
    )
    if code != 0:
        message = 'Failed to inspect docker shadow delta: {0}'.format(
            decode_external_text(stderr).strip()
        )
        raise RuntimeError(message)
    return stdout


def _collect_shadow_worktree_delta_host(
    root: Path,
    *,
    service: str,
    shadow_root: str,
    container_id: str = '',
) -> Tuple[List[str], List[str], List[str]]:
    """Return modified, deleted, and untracked paths from the shadow repo in docker."""
    payload = _run_shadow_git_capture_bytes(
        root,
        service=service,
        shadow_root=shadow_root,
        args=['status', '--porcelain=v1', '-z', '--untracked-files=all'],
        **_container_call_kwargs(container_id),
    )
    return docker_shadow_materialization._parse_shadow_worktree_delta_status(payload)


def _sync_back_worktree_host(
    root: Path,
    *,
    service: str,
    shadow_root: str,
    container_id: str = '',
) -> None:
    """Copy shadow worktree edits back to the host repo."""
    modified, deleted, untracked = _collect_shadow_worktree_delta_host(
        root,
        service=service,
        shadow_root=shadow_root,
        **_container_call_kwargs(container_id),
    )
    deleted_set = set(deleted)
    copy_paths = [path for path in [*modified, *untracked] if path not in deleted_set]
    normalized = docker_shadow_materialization._unique_rel_paths(copy_paths)
    docker_shadow_transfer._copy_shadow_paths_back_host(
        root,
        archive_command=_host_exec_command(
            root,
            service=service,
            command=['tar', '-cf', '-', '-C', str(shadow_root), '--', *normalized],
            container_id=container_id,
        ),
        cwd=root,
        paths=normalized,
    )
    docker_shadow_transfer._delete_host_paths(root, deleted)


def _ensure_shadow_host_ready(
    root: Path,
    *,
    service: str,
    shadow_root: str,
    env: Dict[str, str],
    reuse_shadow_root: bool,
    refresh_shadow_root: bool,
    container_id: str = '',
) -> str:
    """Ensure one host-side shadow root is ready for execution."""
    if reuse_shadow_root:
        state = docker_shadow_state._load_shadow_state(root, shadow_root=shadow_root)
        return str(state.get('docker_source_objects_dir') or '').strip()
    if refresh_shadow_root:
        try:
            source_objects_dir = _refresh_shadow_host(
                root,
                service,
                shadow_root,
                env,
                **_container_call_kwargs(container_id),
            )
        except (OSError, RuntimeError):
            docker_shadow_state._delete_shadow_state(root, shadow_root=shadow_root)
        else:
            if source_objects_dir is not None:
                return str(source_objects_dir or '')
    return _materialize_shadow_host(
        root,
        service,
        shadow_root,
        env,
        **_container_call_kwargs(container_id),
    )


def _prepare_host_shadow(
    root: Path,
    *,
    service: str,
    shadow_root: str,
    env: Optional[Dict[str, str]] = None,
    container_id: str = '',
) -> int:
    """Materialize one explicit reusable host-side shadow root."""
    request = _build_host_request(
        service=service,
        shadow_root=shadow_root,
        sync_back=shadow_shared._SYNC_BACK_NONE,
        command=[],
        prepare_only=True,
    )
    effective_root, ephemeral = shadow_shared._resolve_shadow_root(request.shadow_root)
    source_objects_dir = _materialize_shadow_host(
        root,
        request.service,
        effective_root,
        sanitize_shadow_env(env),
        **_container_call_kwargs(container_id),
    )
    shadow_shared._store_shadow_state(
        root,
        shadow_root=effective_root,
        ephemeral=ephemeral,
        docker_container_id=container_id,
        docker_source_objects_dir=source_objects_dir,
        docker_alternates_target=source_objects_dir,
    )
    return 0


def _cleanup_host_shadow(
    root: Path,
    *,
    service: str,
    shadow_root: str,
    container_id: str = '',
) -> int:
    """Remove one explicit reusable host-side shadow root and its metadata."""
    request = _build_host_request(
        service=service,
        shadow_root=shadow_root,
        sync_back=shadow_shared._SYNC_BACK_NONE,
        command=[],
        cleanup_only=True,
    )
    effective_root, ephemeral = shadow_shared._resolve_shadow_root(request.shadow_root)
    _remove_shadow_root_host(
        root,
        request.service,
        effective_root,
        **_container_call_kwargs(container_id),
    )
    shadow_shared._delete_shadow_state(root, shadow_root=effective_root, ephemeral=ephemeral)
    return 0


def _run_host_shadow_result(
    root: Path,
    *,
    service: str,
    command: Sequence[str],
    env: Optional[Dict[str, str]] = None,
    sync_back: str,
    shadow_root: Optional[str] = None,
    reuse_shadow_root: bool = False,
    refresh_shadow_root: bool = False,
    container_id: str = '',
    result_runner: Optional[Callable[..., subprocess.CompletedProcess]] = None,
) -> subprocess.CompletedProcess:
    """Run one host-side shadow command and return a completed-process-style result."""
    request = _build_host_request(
        service=service,
        shadow_root=shadow_root,
        sync_back=sync_back,
        command=command,
        reuse_shadow_root=reuse_shadow_root,
        refresh_shadow_root=refresh_shadow_root,
    )
    effective_root, ephemeral = shadow_shared._resolve_shadow_root(request.shadow_root)
    shadow_env = sanitize_shadow_env(env)
    try:
        source_objects_dir = _ensure_shadow_host_ready(
            root,
            service=request.service,
            shadow_root=effective_root,
            env=shadow_env,
            reuse_shadow_root=request.reuse_shadow_root,
            refresh_shadow_root=request.refresh_shadow_root,
            **_container_call_kwargs(container_id),
        )
        result = _run_shadow_command_host_result(
            root,
            service=request.service,
            shadow_root=effective_root,
            command=request.command,
            env=shadow_env,
            result_runner=result_runner,
            **_container_call_kwargs(container_id),
        )
        if request.sync_back == shadow_shared._SYNC_BACK_WORKTREE:
            _sync_back_worktree_host(
                root,
                service=request.service,
                shadow_root=effective_root,
                **_container_call_kwargs(container_id),
            )
        if int(result.returncode) == 0:
            shadow_shared._store_shadow_state(
                root,
                shadow_root=effective_root,
                ephemeral=ephemeral,
                docker_container_id=container_id,
                docker_source_objects_dir=source_objects_dir,
                docker_alternates_target=source_objects_dir,
            )
        else:
            shadow_shared._delete_shadow_state(
                root, shadow_root=effective_root, ephemeral=ephemeral
            )
        return result
    except Exception:
        shadow_shared._delete_shadow_state(root, shadow_root=effective_root, ephemeral=ephemeral)
        raise
    finally:
        if ephemeral and not request.reuse_shadow_root:
            with contextlib.suppress(RuntimeError):
                _remove_shadow_root_host(
                    root,
                    request.service,
                    effective_root,
                    **_container_call_kwargs(container_id),
                )


def _run_host(parsed) -> int:
    """Execute one host-driven shadow run inside the docker gate."""
    root = repo_root()
    service = str(parsed.service)
    env = shadow_shared._parse_env_entries(parsed.env_entries)
    container_id = _resolve_gate_container_id(root, service)
    if parsed.cleanup_only:
        return _cleanup_host_shadow(
            root,
            service=service,
            shadow_root=str(parsed.shadow_root),
            container_id=container_id,
        )
    if parsed.prepare_only:
        return _prepare_host_shadow(
            root,
            service=service,
            shadow_root=str(parsed.shadow_root),
            env=env,
            container_id=container_id,
        )
    return int(
        _run_host_shadow_result(
            root,
            service=service,
            command=parsed.command,
            env=env,
            sync_back=str(parsed.sync_back),
            shadow_root=str(parsed.shadow_root),
            reuse_shadow_root=bool(getattr(parsed, 'reuse_shadow_root', False)),
            refresh_shadow_root=bool(getattr(parsed, 'refresh_shadow_root', False)),
            container_id=container_id,
        ).returncode
    )
