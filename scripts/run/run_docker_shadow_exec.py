"""Materialize a local shadow repo for Docker-gated commands and execute inside it.

Responsibility: Keep Docker-backed repo commands off slow bind mounts by running them from a
container-local shadow workspace.
Usage: python -m scripts.run.run_docker_shadow_exec --service gate-dev -- python -m ...
Boundary: Host mode syncs a repo snapshot into the running gate container; container mode syncs
the bind-mounted repo into a local shadow root before re-executing one command there.
"""

# ============================================================================
# Imports
# ============================================================================

import contextlib
import os
import shlex
import shutil
import subprocess
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.cli.config import CONFIG_OPTION
from di_effect_tooling.cli.config import CONFIG_SECTION_OPTION
from di_effect_tooling.cli.config import LOG_JSON_OPTION
from di_effect_tooling.cli.config import apply_cli_options
from di_effect_tooling.cli.runtime import run_app
from di_effect_tooling.cli.runtime import typer
from di_effect_tooling.repo.bootstrap import bootstrap_script
from di_effect_tooling.repo.docker_exec import build_host_exec_builder
from di_effect_tooling.repo.docker_exec import build_host_exec_command
from di_effect_tooling.repo.docker_exec import resolve_compose_service_container_id
from di_effect_tooling.repo.env import resolve_tools_env_file
from di_effect_tooling.repo.pythonpath import build_mapped_pythonpath
from di_effect_tooling.repo.pythonpath import build_pythonpath
from di_effect_tooling.repo.root import repo_root
from di_effect_tooling.repo.shadow_env import sanitize_shadow_env
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack_defaults import AUTONOMY_COMPOSE_REL
from scripts.run import docker_shadow_materialization
from scripts.run import docker_shadow_transfer

# ============================================================================
# Config
# ============================================================================

SCRIPT_ROOT = bootstrap_script(Path(__file__))
DEFAULT_GATE_SERVICE = 'gate-dev'
DEFAULT_SHADOW_ROOT = '/tmp/di-effect-shadow/repo'
CONTAINER_REPO_ROOT = '/workspace'
DOCKER_GATE_MARKER_ENV = 'DI_EFFECT_IN_DOCKER_GATE'
DOCKER_SHADOW_ACTIVE_ENV = 'DI_EFFECT_DOCKER_SHADOW_ACTIVE'
CHANGED_FILES_MANIFEST_ENV = 'DI_EFFECT_CHANGED_FILES_MANIFEST'
MCP_EVENT_LOG_PATH_ENV = 'DI_EFFECT_MCP_EVENT_LOG_PATH'
SYNC_BACK_NONE = 'none'
SYNC_BACK_WORKTREE = 'worktree'

# ============================================================================
# CLI
# ============================================================================

app = typer.Typer(
    help='Run one repo command from a Docker-local shadow workspace.',
    add_completion=False,
    context_settings={
        'allow_extra_args': True,
        'ignore_unknown_options': True,
    },
)

SERVICE_OPTION = typer.Option(
    DEFAULT_GATE_SERVICE,
    '--service',
    help='Compose service name. Defaults to gate-dev.',
)

SHADOW_ROOT_OPTION = typer.Option(
    DEFAULT_SHADOW_ROOT,
    '--shadow-root',
    help='Container-local shadow root path.',
)

SYNC_BACK_OPTION = typer.Option(
    SYNC_BACK_NONE,
    '--sync-back',
    help='Whether to copy shadow worktree edits back to the host repo after execution.',
)

PREPARE_ONLY_OPTION = typer.Option(
    False,
    '--prepare-only',
    help='Materialize one explicit shadow root and exit without running a command.',
)

CLEANUP_ONLY_OPTION = typer.Option(
    False,
    '--cleanup-only',
    help='Remove one explicit shadow root and exit without running a command.',
)

REUSE_SHADOW_ROOT_OPTION = typer.Option(
    False,
    '--reuse-shadow-root',
    help='Reuse one explicit shadow root without re-materializing or cleaning it up.',
)

REFRESH_SHADOW_ROOT_OPTION = typer.Option(
    False,
    '--refresh-shadow-root',
    help='Refresh one explicit shadow root incrementally when it is still safe to do so.',
)

ENV_OPTION = typer.Option(
    None,
    '--env',
    help='Environment override passed through to the shadow command (KEY=VALUE).',
)


def _normalize_remainder(items: Sequence[str]) -> List[str]:
    """Normalize the passthrough command payload after `--`."""
    tokens = list(items)
    if tokens[:1] == ['--']:
        tokens = tokens[1:]
    return [str(item) for item in tokens if str(item)]


def _normalize_sync_back(value: str) -> str:
    """Return one validated sync-back mode token."""
    token = str(value or '').strip().lower()
    if token in {SYNC_BACK_NONE, SYNC_BACK_WORKTREE}:
        return token
    message = 'Invalid --sync-back "{0}". Expected one of: {1}, {2}.'.format(
        value,
        SYNC_BACK_NONE,
        SYNC_BACK_WORKTREE,
    )
    raise ValueError(message)


def _resolve_shadow_root(raw: str) -> Tuple[str, bool]:
    """Return the effective shadow root path and whether it is ephemeral."""
    token = str(raw or '').strip() or DEFAULT_SHADOW_ROOT
    if token != DEFAULT_SHADOW_ROOT:
        return token, False
    suffix = '{0}-{1}'.format(os.getpid(), time.time_ns())
    return '{0}-{1}'.format(token.rstrip('/'), suffix), True


def _validate_parsed_modes(parsed) -> None:
    """Validate lifecycle flags and command requirements."""
    reuse_shadow_root = bool(getattr(parsed, 'reuse_shadow_root', False))
    refresh_shadow_root = bool(getattr(parsed, 'refresh_shadow_root', False))
    if parsed.prepare_only and parsed.cleanup_only:
        raise ValueError(
            'run_docker_shadow_exec does not allow both --prepare-only and --cleanup-only.'
        )
    if reuse_shadow_root and (parsed.prepare_only or parsed.cleanup_only):
        raise ValueError(
            'run_docker_shadow_exec does not allow --reuse-shadow-root with prepare/cleanup modes.'
        )
    if refresh_shadow_root and (parsed.prepare_only or parsed.cleanup_only):
        raise ValueError(
            'run_docker_shadow_exec does not allow --refresh-shadow-root with prepare/cleanup modes.'
        )
    if reuse_shadow_root and refresh_shadow_root:
        raise ValueError(
            'run_docker_shadow_exec does not allow --reuse-shadow-root with --refresh-shadow-root.'
        )
    requires_explicit_shadow_root = (
        bool(parsed.prepare_only)
        or bool(parsed.cleanup_only)
        or reuse_shadow_root
        or refresh_shadow_root
    )
    shadow_root = str(parsed.shadow_root or '').strip()
    if requires_explicit_shadow_root and shadow_root == DEFAULT_SHADOW_ROOT:
        raise ValueError(
            'run_docker_shadow_exec requires an explicit --shadow-root for prepare/cleanup/reuse/refresh modes.'
        )
    if parsed.command and (parsed.prepare_only or parsed.cleanup_only):
        raise ValueError('run_docker_shadow_exec lifecycle modes do not accept a command after --.')
    if not parsed.command and not (parsed.prepare_only or parsed.cleanup_only):
        raise ValueError('run_docker_shadow_exec requires one command after --.')


@app.command()
def run(
    ctx: typer.Context,
    service: str = SERVICE_OPTION,
    shadow_root: str = SHADOW_ROOT_OPTION,
    sync_back: str = SYNC_BACK_OPTION,
    prepare_only: bool = PREPARE_ONLY_OPTION,
    cleanup_only: bool = CLEANUP_ONLY_OPTION,
    reuse_shadow_root: bool = REUSE_SHADOW_ROOT_OPTION,
    refresh_shadow_root: bool = REFRESH_SHADOW_ROOT_OPTION,
    env_entries: Optional[List[str]] = ENV_OPTION,
    config_path: Optional[str] = CONFIG_OPTION,
    config_section: Optional[str] = CONFIG_SECTION_OPTION,
    log_json: bool = LOG_JSON_OPTION,
) -> int:
    """Run one command inside a Docker-local shadow repo."""
    command = _normalize_remainder(list(ctx.args or []))
    parsed = SimpleNamespace(
        service=str(service),
        shadow_root=str(shadow_root),
        sync_back=_normalize_sync_back(sync_back),
        prepare_only=bool(prepare_only),
        cleanup_only=bool(cleanup_only),
        reuse_shadow_root=bool(reuse_shadow_root),
        refresh_shadow_root=bool(refresh_shadow_root),
        env_entries=list(env_entries or []),
        command=command,
    )
    apply_cli_options(
        ctx,
        parsed,
        config_path=config_path,
        config_section=config_section,
        log_json=log_json,
        script_path=Path(__file__),
    )
    _validate_parsed_modes(parsed)
    if os.environ.get(DOCKER_GATE_MARKER_ENV) == '1':
        return _run_container(parsed)
    return _run_host(parsed)


# ============================================================================
# Helpers
# ============================================================================


def _compose_base_command(root: Path) -> List[str]:
    """Build the canonical docker compose base command for autonomy gates."""
    command = ['docker', 'compose']
    env_file = resolve_tools_env_file(root)
    if env_file is not None:
        command.extend(['--env-file', str(env_file)])
    command.extend(
        [
            '--project-name',
            AUTONOMY_COMPOSE_PROJECT_NAME,
            '-f',
            str((root / AUTONOMY_COMPOSE_REL).resolve()),
        ]
    )
    return command


def _run_process(
    command: Sequence[str],
    *,
    cwd: Path,
    env: Optional[Dict[str, str]] = None,
    stdin=None,
    stdout=None,
    stderr=None,
) -> subprocess.CompletedProcess:
    """Run one subprocess without shell expansion."""
    return subprocess.run(  # noqa: S603
        list(command),
        cwd=str(cwd),
        env=env,
        stdin=stdin,
        stdout=stdout,
        stderr=stderr,
        check=False,
    )


def _run_capture(
    command: Sequence[str],
    *,
    cwd: Path,
    env: Optional[Dict[str, str]] = None,
) -> Tuple[int, bytes, bytes]:
    """Run one subprocess and return captured binary output."""
    result = _run_process(
        command,
        cwd=cwd,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return int(result.returncode), bytes(result.stdout or b''), bytes(result.stderr or b'')


def _run_git_capture_bytes(root: Path, args: Sequence[str]) -> bytes:
    """Run one git command and return captured binary stdout."""
    code, stdout, stderr = _run_capture(['git', *args], cwd=root)
    if code != 0:
        message = 'git command failed ({0}): {1}'.format(
            code,
            stderr.decode('utf-8', errors='replace').strip(),
        )
        raise RuntimeError(message)
    return stdout


def _run_git_null_lines(root: Path, args: Sequence[str]) -> List[str]:
    """Run one git command that emits NUL-delimited relative paths."""
    return docker_shadow_materialization._split_null_lines(_run_git_capture_bytes(root, args))


def _parse_env_entries(entries: Sequence[str]) -> Dict[str, str]:
    """Parse repeated KEY=VALUE assignments."""
    env: Dict[str, str] = {}
    for raw in entries:
        token = str(raw or '').strip()
        if not token:
            continue
        if '=' not in token:
            message = 'Invalid --env value "{0}"; expected KEY=VALUE.'.format(token)
            raise ValueError(message)
        key, value = token.split('=', 1)
        key = key.strip()
        if not key:
            message = 'Invalid --env value "{0}"; empty KEY.'.format(token)
            raise ValueError(message)
        env[key] = value
    return env


def _resolve_gate_container_id(root: Path, service: str) -> str:
    """Resolve the running gate container id once for one host-side shadow run."""
    return resolve_compose_service_container_id(
        root=root,
        compose_base_command=_compose_base_command(root),
        service_name=service,
        project_name=AUTONOMY_COMPOSE_PROJECT_NAME,
        run_capture=_run_capture,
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
        compose_base_command=_compose_base_command(root),
        service_name=service,
        command=command,
        env=env,
        container_id=container_id,
        stdin_open=stdin_open,
        workdir=workdir,
    )


def _reset_shadow_root_local(path: Path) -> None:
    """Remove and recreate one local shadow root."""
    _remove_shadow_root_local(path)
    path.mkdir(parents=True, exist_ok=True)


def _remove_shadow_root_local(path: Path) -> None:
    """Remove one local shadow root when it exists."""
    with contextlib.suppress(FileNotFoundError):
        shutil.rmtree(str(path))


def _reset_shadow_root_host(
    root: Path,
    service: str,
    shadow_root: str,
    *,
    container_id: str = '',
) -> None:
    """Remove and recreate one host-driven shadow root inside the gate container."""
    result = _run_process(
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
    result = _run_process(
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


def _materialize_shadow_local(source_root: Path, shadow_root: Path, env: Dict[str, str]) -> None:
    """Materialize the selected repo snapshot into one local shadow root."""
    docker_shadow_materialization._materialize_shadow_local(
        source_root,
        shadow_root,
        env,
        reset_shadow_root_fn=_reset_shadow_root_local,
        run_git_capture_bytes_fn=_run_git_capture_bytes,
        run_git_null_lines_fn=_run_git_null_lines,
    )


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
        run_git_null_lines_fn=_run_git_null_lines,
        compose_base_command_fn=_compose_base_command,
        run_capture_fn=_run_capture,
        run_process_fn=_run_process,
        repo_root_in_container=CONTAINER_REPO_ROOT,
        exec_command_builder=build_host_exec_builder(
            compose_base_command=_compose_base_command(root),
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
        compose_base_command_fn=_compose_base_command,
        run_git_capture_bytes_fn=_run_git_capture_bytes,
        run_capture_fn=_run_capture,
        run_process_fn=_run_process,
        repo_root_in_container=CONTAINER_REPO_ROOT,
        exec_command_builder=build_host_exec_builder(
            compose_base_command=_compose_base_command(root),
            service_name=service,
            container_id=container_id,
        ),
        container_id=container_id,
    )


def _shadow_command_env(
    base_env: Dict[str, str],
    shadow_root: str,
    *,
    pythonpath: str,
) -> Dict[str, str]:
    """Build the environment used for one shadow command."""
    env = sanitize_shadow_env(base_env)
    env[DOCKER_SHADOW_ACTIVE_ENV] = '1'
    env['AUTONOMY_REPO_ROOT'] = str(shadow_root)
    env['PYTHONPATH'] = str(pythonpath)
    env['PYTHONPYCACHEPREFIX'] = _shadow_pycache_prefix(shadow_root)
    return env


def _shadow_command_env_host(
    root: Path,
    base_env: Dict[str, str],
    shadow_root: str,
) -> Dict[str, str]:
    """Build the environment for one host-driven shadow command."""
    return _shadow_command_env(
        base_env,
        shadow_root,
        pythonpath=build_mapped_pythonpath(root, shadow_root, pathsep=':'),
    )


def _shadow_command_env_local(
    base_env: Dict[str, str],
    shadow_root: Path,
) -> Dict[str, str]:
    """Build the environment for one container-local shadow command."""
    return _shadow_command_env(
        base_env,
        str(shadow_root),
        pythonpath=build_pythonpath(shadow_root),
    )


def _shadow_pycache_prefix(shadow_root: str) -> str:
    """Return one per-invocation pycache path rooted under the shadow repo."""
    suffix = '{0}-{1}'.format(os.getpid(), time.time_ns())
    return '{0}/var/cache/pycache/{1}'.format(str(shadow_root).rstrip('/'), suffix)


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
    result = _run_process(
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


def _run_shadow_command_local(
    *,
    shadow_root: Path,
    command: Sequence[str],
    env: Dict[str, str],
) -> int:
    """Run one shadowed repo command from inside the gate container."""
    command_env = dict(os.environ)
    command_env.update(_shadow_command_env_local(env, shadow_root))
    result = _run_process(
        list(command),
        cwd=shadow_root,
        env=command_env,
    )
    return int(result.returncode)


def _collect_shadow_worktree_delta_local(
    shadow_root: Path,
) -> Tuple[List[str], List[str], List[str]]:
    """Return modified, deleted, and untracked shadow paths."""
    payload = _run_git_capture_bytes(
        shadow_root,
        ['status', '--porcelain=v1', '-z', '--untracked-files=all'],
    )
    return docker_shadow_materialization._parse_shadow_worktree_delta_status(payload)


def _run_shadow_git_capture_bytes(
    root: Path,
    *,
    service: str,
    shadow_root: str,
    args: Sequence[str],
    container_id: str = '',
) -> bytes:
    """Run one git command inside the docker shadow repo and return binary stdout."""
    code, stdout, stderr = _run_capture(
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
            stderr.decode('utf-8', errors='replace').strip()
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


def _delete_shadow_state(source_root: Path, *, shadow_root: str, ephemeral: bool) -> None:
    """Drop reusable shadow metadata when one explicit shadow root becomes unsafe."""
    if ephemeral:
        return
    docker_shadow_materialization._delete_shadow_state(source_root, shadow_root=shadow_root)


def _store_shadow_state(
    source_root: Path,
    *,
    shadow_root: str,
    ephemeral: bool,
    docker_container_id: str = '',
    docker_source_objects_dir: str = '',
    docker_alternates_target: str = '',
) -> None:
    """Persist reusable shadow metadata only for one explicit shadow root."""
    if ephemeral:
        return
    docker_shadow_materialization._store_shadow_state_from_source(
        source_root,
        shadow_root=shadow_root,
        run_git_capture_bytes_fn=_run_git_capture_bytes,
        docker_container_id=docker_container_id,
        docker_source_objects_dir=docker_source_objects_dir,
        docker_alternates_target=docker_alternates_target,
    )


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
        state = docker_shadow_materialization._load_shadow_state(root, shadow_root=shadow_root)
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
            docker_shadow_materialization._delete_shadow_state(root, shadow_root=shadow_root)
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
                run_git_capture_bytes_fn=_run_git_capture_bytes,
            ):
                return
        except (OSError, RuntimeError):
            docker_shadow_materialization._delete_shadow_state(
                source_root,
                shadow_root=str(shadow_root),
            )
    _materialize_shadow_local(source_root, shadow_root, env)


def _run_host(parsed) -> int:
    """Execute one host-driven shadow run inside the docker gate."""
    root = repo_root()
    service = str(parsed.service)
    env = _parse_env_entries(parsed.env_entries)
    shadow_root, ephemeral = _resolve_shadow_root(str(parsed.shadow_root))
    reuse_shadow_root = bool(getattr(parsed, 'reuse_shadow_root', False))
    refresh_shadow_root = bool(getattr(parsed, 'refresh_shadow_root', False))
    container_id = _resolve_gate_container_id(root, service)
    if parsed.cleanup_only:
        _remove_shadow_root_host(root, service, shadow_root, **_container_call_kwargs(container_id))
        _delete_shadow_state(root, shadow_root=shadow_root, ephemeral=ephemeral)
        return 0
    try:
        if parsed.prepare_only:
            source_objects_dir = _materialize_shadow_host(
                root,
                service,
                shadow_root,
                env,
                **_container_call_kwargs(container_id),
            )
            _store_shadow_state(
                root,
                shadow_root=shadow_root,
                ephemeral=ephemeral,
                docker_container_id=container_id,
                docker_source_objects_dir=source_objects_dir,
                docker_alternates_target=source_objects_dir,
            )
            return 0
        source_objects_dir = _ensure_shadow_host_ready(
            root,
            service=service,
            shadow_root=shadow_root,
            env=env,
            reuse_shadow_root=reuse_shadow_root,
            refresh_shadow_root=refresh_shadow_root,
            **_container_call_kwargs(container_id),
        )
        code = _run_shadow_command_host(
            root,
            service=service,
            shadow_root=shadow_root,
            command=parsed.command,
            env=env,
            **_container_call_kwargs(container_id),
        )
        if parsed.sync_back == SYNC_BACK_WORKTREE:
            _sync_back_worktree_host(
                root,
                service=service,
                shadow_root=shadow_root,
                **_container_call_kwargs(container_id),
            )
        if code == 0:
            _store_shadow_state(
                root,
                shadow_root=shadow_root,
                ephemeral=ephemeral,
                docker_container_id=container_id,
                docker_source_objects_dir=source_objects_dir,
                docker_alternates_target=source_objects_dir,
            )
        else:
            _delete_shadow_state(root, shadow_root=shadow_root, ephemeral=ephemeral)
        return int(code)
    except Exception:
        _delete_shadow_state(root, shadow_root=shadow_root, ephemeral=ephemeral)
        raise
    finally:
        if ephemeral and not parsed.prepare_only and not reuse_shadow_root:
            with contextlib.suppress(RuntimeError):
                _remove_shadow_root_host(
                    root,
                    service,
                    shadow_root,
                    **_container_call_kwargs(container_id),
                )


def _run_container(parsed) -> int:
    """Execute one container-local shadow run from an existing docker gate shell."""
    source_root = repo_root()
    shadow_root_raw, ephemeral = _resolve_shadow_root(str(parsed.shadow_root))
    shadow_root = Path(shadow_root_raw)
    env = _parse_env_entries(parsed.env_entries)
    reuse_shadow_root = bool(getattr(parsed, 'reuse_shadow_root', False))
    refresh_shadow_root = bool(getattr(parsed, 'refresh_shadow_root', False))
    if parsed.cleanup_only:
        _remove_shadow_root_local(shadow_root)
        _delete_shadow_state(source_root, shadow_root=str(shadow_root), ephemeral=ephemeral)
        return 0
    try:
        if parsed.prepare_only:
            _materialize_shadow_local(source_root, shadow_root, env)
            _store_shadow_state(source_root, shadow_root=str(shadow_root), ephemeral=ephemeral)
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
        if parsed.sync_back == SYNC_BACK_WORKTREE:
            _sync_back_worktree_local(source_root, shadow_root)
        if code == 0:
            _store_shadow_state(source_root, shadow_root=str(shadow_root), ephemeral=ephemeral)
        else:
            _delete_shadow_state(source_root, shadow_root=str(shadow_root), ephemeral=ephemeral)
        return int(code)
    except Exception:
        _delete_shadow_state(source_root, shadow_root=str(shadow_root), ephemeral=ephemeral)
        raise
    finally:
        if ephemeral and not parsed.prepare_only and not reuse_shadow_root:
            _remove_shadow_root_local(shadow_root)


# ============================================================================
# Main
# ============================================================================


def main(argv: Optional[Sequence[str]] = None) -> int:
    """CLI entrypoint."""
    del argv
    return run_app(app)


if __name__ == '__main__':
    raise SystemExit(main())
