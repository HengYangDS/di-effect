"""Shared hook shadow execution and lifecycle helpers."""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import cast

from _hook.repo.surfaces.docker import load_docker_shadow_host_module
from _hook.repo.surfaces.docker import load_shadow_env_module

# ============================================================================
# Types and Constants
# ============================================================================

_SHARED_SHADOW_ROOT_PREFIX = (
    Path('/').joinpath('tmp', 'di-effect-shadow', 'repo-hook-shared').as_posix()
)
_PERSISTENT_SHADOW_ROOT_PREFIX = (
    Path('/').joinpath('tmp', 'di-effect-shadow', 'repo-hook-cache').as_posix()
)

# ============================================================================
# Private Helpers
# ============================================================================


def _docker_shadow_host_runtime(root: Optional[Path] = None) -> object:
    """Load the shared docker-shadow host runtime lazily for direct hook execution."""
    del root
    return load_docker_shadow_host_module()


def _docker_shadow_command(
    *,
    command: Sequence[str],
    python_executable: str,
    module_name: str,
    service: str,
    sync_back: str,
    env: Optional[Dict[str, str]] = None,
    shadow_root: Optional[str] = None,
    reuse_shadow_root: bool = False,
    refresh_shadow_root: bool = False,
) -> List[str]:
    """Build the host-side shadow execution command."""
    shadow_env_module = load_shadow_env_module()
    command_line = [
        python_executable,
        '-m',
        module_name,
        '--service',
        service,
        '--sync-back',
        sync_back,
    ]
    if shadow_root:
        command_line.extend(['--shadow-root', str(shadow_root)])
    if reuse_shadow_root:
        command_line.append('--reuse-shadow-root')
    if refresh_shadow_root:
        command_line.append('--refresh-shadow-root')
    for key, value in sorted(dict(shadow_env_module.sanitize_shadow_env(env)).items()):
        command_line.extend(['--env', f'{key}={value}'])
    command_line.append('--')
    command_line.extend(list(command))
    return command_line


def _run_docker_shadow(
    root: Path,
    *,
    command: Sequence[str],
    service: str,
    sync_back: str,
    env: Optional[Dict[str, str]] = None,
    shadow_root: Optional[str] = None,
    reuse_shadow_root: bool = False,
    refresh_shadow_root: bool = False,
) -> int:
    """Run one shadowed Docker gate command directly through the host runtime."""
    runtime = _docker_shadow_host_runtime(root)
    result = runtime._run_host_shadow_result(
        root,
        service=service,
        command=command,
        env=env,
        sync_back=sync_back,
        shadow_root=shadow_root,
        reuse_shadow_root=reuse_shadow_root,
        refresh_shadow_root=refresh_shadow_root,
    )
    return int(result.returncode)


def _run_docker_shadow_result(
    root: Path,
    *,
    command: Sequence[str],
    service: str,
    sync_back: str,
    result_runner: Callable[..., subprocess.CompletedProcess],
    env: Optional[Dict[str, str]] = None,
    shadow_root: Optional[str] = None,
    reuse_shadow_root: bool = False,
    refresh_shadow_root: bool = False,
) -> subprocess.CompletedProcess:
    """Run one shadowed Docker gate command directly and return the completed result."""
    runtime = _docker_shadow_host_runtime(root)
    return cast(
        subprocess.CompletedProcess,
        runtime._run_host_shadow_result(
            root,
            service=service,
            command=command,
            env=env,
            sync_back=sync_back,
            shadow_root=shadow_root,
            reuse_shadow_root=reuse_shadow_root,
            refresh_shadow_root=refresh_shadow_root,
            result_runner=result_runner,
        ),
    )


def _prepare_docker_shadow(
    root: Path,
    *,
    service: str,
    shadow_root: str,
    env: Optional[Dict[str, str]] = None,
) -> int:
    """Materialize one explicit reusable Docker shadow root directly."""
    runtime = _docker_shadow_host_runtime(root)
    return int(
        runtime._prepare_host_shadow(
            root,
            service=service,
            shadow_root=shadow_root,
            env=env,
        )
    )


def _cleanup_docker_shadow(
    root: Path,
    *,
    service: str,
    shadow_root: str,
) -> int:
    """Remove one explicit reusable Docker shadow root directly."""
    runtime = _docker_shadow_host_runtime(root)
    return int(
        runtime._cleanup_host_shadow(
            root,
            service=service,
            shadow_root=shadow_root,
        )
    )


def _shared_shadow_root() -> str:
    """Return one explicit shared shadow root path for one reusable hook batch."""
    return f'{_SHARED_SHADOW_ROOT_PREFIX}-{os.getpid()}-{_time_ns()}'


def _time_ns() -> int:
    """Return a nanosecond timestamp across supported Python versions."""
    time_ns = getattr(time, 'time_ns', None)
    if time_ns is not None:
        return int(time_ns())
    return int(time.time() * 1000000000)


def _persistent_shadow_root(repo_root: Path, *, hook_label: str, service: str) -> str:
    """Return one stable per-repo shadow root path for one hook/service pair."""
    repo_token = hashlib.sha256(str(repo_root.resolve()).encode('utf-8')).hexdigest()[:12]
    label_token = (
        ''.join(
            char if char.isalnum() else '-'
            for char in f'{str(hook_label).strip().lower()}-{str(service).strip().lower()}'
        ).strip('-')
        or 'hook-gate'
    )
    return f'{_PERSISTENT_SHADOW_ROOT_PREFIX}/{label_token}-{repo_token}'


def _count_reusable_shadow_segment(
    steps: Sequence[Mapping[str, object]],
    start_index: int,
    *,
    can_reuse: Callable[[Mapping[str, object]], bool],
) -> int:
    """Count consecutive reusable steps from one start index."""
    count = 0
    for index in range(start_index, len(steps)):
        if not can_reuse(steps[index]):
            break
        count += 1
    return count


def _prepare_shared_shadow_root_timed(
    *,
    hook_label: str,
    root: Path,
    host_mode: bool,
    shared_shadow: bool,
    batch_label: str,
    shared_env: Optional[dict],
    service: str,
    prepare_docker_shadow: Callable[..., int],
) -> Tuple[Optional[str], int, float]:
    """Prepare one shared shadow root and return the elapsed lifecycle time."""
    started = time.monotonic()
    shadow_root, prepare_code = _prepare_shared_shadow_root(
        hook_label=hook_label,
        root=root,
        host_mode=host_mode,
        shared_shadow=shared_shadow,
        batch_label=batch_label,
        shared_env=shared_env,
        service=service,
        prepare_docker_shadow=prepare_docker_shadow,
    )
    return shadow_root, int(prepare_code), time.monotonic() - started


def _prepare_shared_shadow_root(
    *,
    hook_label: str,
    root: Path,
    host_mode: bool,
    shared_shadow: bool,
    batch_label: str,
    shared_env: Optional[dict],
    service: str,
    prepare_docker_shadow: Callable[..., int],
) -> Tuple[Optional[str], int]:
    """Prepare one shared shadow root for one reusable docker batch when requested."""
    if host_mode or not shared_shadow:
        return None, 0
    shadow_root = _shared_shadow_root()
    sys.stdout.write(
        f'[{hook_label}] preparing shared shadow root for {batch_label}: {shadow_root}\n'
    )
    prepare_code = prepare_docker_shadow(
        root,
        service=service,
        shadow_root=shadow_root,
        env=shared_env,
    )
    if prepare_code != 0:
        sys.stdout.write(
            f'[{hook_label}] failed to prepare shared shadow root (exit={prepare_code})\n'
        )
        return None, int(prepare_code)
    return shadow_root, 0


def _cleanup_shared_shadow_root_timed(
    *,
    hook_label: str,
    root: Path,
    shadow_root: Optional[str],
    service: str,
    cleanup_docker_shadow: Callable[..., int],
) -> float:
    """Clean one shared shadow root and return the elapsed lifecycle time."""
    if not shadow_root:
        return 0.0
    started = time.monotonic()
    _cleanup_shared_shadow_root(
        hook_label=hook_label,
        root=root,
        shadow_root=shadow_root,
        service=service,
        cleanup_docker_shadow=cleanup_docker_shadow,
    )
    return time.monotonic() - started


def _cleanup_shared_shadow_root(
    *,
    hook_label: str,
    root: Path,
    shadow_root: Optional[str],
    service: str,
    cleanup_docker_shadow: Callable[..., int],
) -> None:
    """Best-effort cleanup for one shared shadow root."""
    if not shadow_root:
        return
    cleanup_code = cleanup_docker_shadow(
        root,
        service=service,
        shadow_root=shadow_root,
    )
    if cleanup_code != 0:
        sys.stderr.write(
            f'[{hook_label}] WARN: failed to clean shared shadow root {shadow_root} (exit={cleanup_code}).\n'
        )
