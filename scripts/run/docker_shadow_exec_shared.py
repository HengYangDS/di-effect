"""Shared Docker shadow helper internals.

Responsibility: provide reusable parsing, process, state, and environment helpers for Docker shadow runtime modules.
Usage: imported by sibling Docker shadow runtime scripts.
Boundary: no direct host/container orchestration; callers supply the remaining execution policy.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import subprocess
import time
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.process.commands import decode_external_text
from di_effect_tooling.repo.env import resolve_tools_env_file
from di_effect_tooling.repo.shadow_env import sanitize_shadow_env
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_REL
from scripts.run import docker_shadow_materialization
from scripts.run import docker_shadow_state

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_SHADOW_ROOT = '/tmp/di-effect-shadow/repo'
_CONTAINER_REPO_ROOT = '/workspace'
_DOCKER_GATE_MARKER_ENV = 'DI_EFFECT_IN_DOCKER_GATE'
_DOCKER_SHADOW_ACTIVE_ENV = 'DI_EFFECT_DOCKER_SHADOW_ACTIVE'
_SYNC_BACK_NONE = 'none'
_SYNC_BACK_WORKTREE = 'worktree'

# ============================================================================
# Helpers
# ============================================================================


def _normalize_remainder(items: Sequence[str]) -> List[str]:
    """Normalize the passthrough command payload after `--`."""
    tokens = list(items)
    if tokens[:1] == ['--']:
        tokens = tokens[1:]
    return [str(item) for item in tokens if str(item)]


def _normalize_sync_back(value: str) -> str:
    """Return one validated sync-back mode token."""
    token = str(value or '').strip().lower()
    if token in {_SYNC_BACK_NONE, _SYNC_BACK_WORKTREE}:
        return token
    message = 'Invalid --sync-back "{0}". Expected one of: {1}, {2}.'.format(
        value,
        _SYNC_BACK_NONE,
        _SYNC_BACK_WORKTREE,
    )
    raise ValueError(message)


def _time_ns() -> int:
    """Return the current time in nanoseconds with fallback for Python 3.6."""
    try:
        return time.time_ns()
    except AttributeError:
        return int(time.time() * 1e9)


def _resolve_shadow_root(raw: str) -> Tuple[str, bool]:
    """Return the effective shadow root path and whether it is ephemeral."""
    token = str(raw or '').strip() or _DEFAULT_SHADOW_ROOT
    if token != _DEFAULT_SHADOW_ROOT:
        return token, False
    suffix = '{0}-{1}'.format(os.getpid(), _time_ns())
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
    if requires_explicit_shadow_root and shadow_root == _DEFAULT_SHADOW_ROOT:
        raise ValueError(
            'run_docker_shadow_exec requires an explicit --shadow-root for prepare/cleanup/reuse/refresh modes.'
        )
    if parsed.command and (parsed.prepare_only or parsed.cleanup_only):
        raise ValueError('run_docker_shadow_exec lifecycle modes do not accept a command after --.')
    if not parsed.command and not (parsed.prepare_only or parsed.cleanup_only):
        raise ValueError('run_docker_shadow_exec requires one command after --.')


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


def _completed_process(
    command: Sequence[str],
    *,
    return_code: int,
    stdout: str = '',
    stderr: str = '',
) -> subprocess.CompletedProcess:
    """Build one completed-process result for direct runtime callers."""
    return subprocess.CompletedProcess(
        list(command),
        int(return_code),
        stdout=stdout,
        stderr=stderr,
    )


def _run_process_result(
    command: Sequence[str],
    *,
    cwd: Path,
    env: Optional[Dict[str, str]] = None,
    result_runner: Optional[Callable[..., subprocess.CompletedProcess]] = None,
) -> subprocess.CompletedProcess:
    """Run one subprocess and return a completed-process-style result."""
    if result_runner is not None:
        return result_runner(list(command), cwd=cwd, env=env)
    result = _run_process(command, cwd=cwd, env=env)
    return _completed_process(command, return_code=int(result.returncode))


def _run_git_capture_bytes(root: Path, args: Sequence[str]) -> bytes:
    """Run one git command and return captured binary stdout."""
    code, stdout, stderr = _run_capture(['git', *args], cwd=root)
    if code != 0:
        message = 'git command failed ({0}): {1}'.format(
            code,
            decode_external_text(stderr).strip(),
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


def _shadow_command_env(
    base_env: Dict[str, str],
    shadow_root: str,
    *,
    pythonpath: str,
) -> Dict[str, str]:
    """Build the environment used for one shadow command."""
    env = sanitize_shadow_env(base_env)
    env[_DOCKER_SHADOW_ACTIVE_ENV] = '1'
    env['AUTONOMY_REPO_ROOT'] = str(shadow_root)
    env['PYTHONPATH'] = str(pythonpath)
    env['PYTHONPYCACHEPREFIX'] = _shadow_pycache_prefix(shadow_root)
    return env


def _shadow_pycache_prefix(shadow_root: str) -> str:
    """Return one per-invocation pycache path rooted under the shadow repo."""
    suffix = '{0}-{1}'.format(os.getpid(), _time_ns())
    return '{0}/var/cache/pycache/{1}'.format(str(shadow_root).rstrip('/'), suffix)


def _delete_shadow_state(source_root: Path, *, shadow_root: str, ephemeral: bool) -> None:
    """Drop reusable shadow metadata when one explicit shadow root becomes unsafe."""
    if ephemeral:
        return
    docker_shadow_state._delete_shadow_state(source_root, shadow_root=shadow_root)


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
