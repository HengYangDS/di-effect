#!/usr/bin/env python
"""Shared Docker gate helpers for repository git hooks.

Responsibility: centralize Docker gate command construction, startup checks, and Python probing.
Usage: imported by git hooks that execute repo gates inside the tracked autonomy container.
Boundary: local Docker CLI/process interaction only; no network calls or repo policy loading.
"""

# ============================================================================
# Imports
# ============================================================================

import shutil
import subprocess
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import Iterable
from typing import List
from typing import Optional
from typing import Sequence
from typing import TextIO
from typing import Tuple

from _hook.repo_loaders import load_docker_exec_module
from _hook.repo_loaders import load_shadow_env_module
from _hook.repo_loaders import load_stdlib_text_module

# ============================================================================
# Exports
# ============================================================================

__all__ = []

# ============================================================================
# Private Helpers
# ============================================================================


def _build_docker_exec_command(**kwargs) -> List[str]:
    """Delegate ``docker exec`` command building to the current-worktree repo helper."""
    module = load_docker_exec_module()
    return list(module.build_docker_exec_command(**kwargs))


def _resolve_compose_service_container_id(**kwargs) -> str:
    """Delegate compose service container lookup to the current-worktree repo helper."""
    module = load_docker_exec_module()
    return str(module.resolve_compose_service_container_id(**kwargs))


def _sanitize_shadow_env(env: Optional[Dict[str, str]]) -> Dict[str, str]:
    """Delegate Docker shadow env filtering to the current-worktree repo helper."""
    module = load_shadow_env_module()
    return dict(module.sanitize_shadow_env(env))


def _compose_path(root: Path, compose_relative: Path) -> Path:
    """Return the absolute compose path for one hook root."""
    return root / compose_relative


def _compose_base_command(
    root: Path,
    *,
    compose_relative: Path,
    project_name: str,
    env_file_resolver: Callable[[Path], Optional[Path]],
) -> List[str]:
    """Build the canonical docker compose base command for one hook."""
    command = ['docker', 'compose']
    env_file = env_file_resolver(root)
    if env_file is not None:
        command.extend(['--env-file', str(env_file)])
    command.extend(
        [
            '--project-name',
            project_name,
            '-f',
            str(_compose_path(root, compose_relative)),
        ]
    )
    return command


def _docker_gate_setup_hint(
    root: Path,
    *,
    compose_relative: Path,
    project_name: str,
    service: str,
    env_file_resolver: Callable[[Path], Optional[Path]],
) -> str:
    """Return the manual bootstrap command for one gate service."""
    return subprocess.list2cmdline(
        [
            *_compose_base_command(
                root,
                compose_relative=compose_relative,
                project_name=project_name,
                env_file_resolver=env_file_resolver,
            ),
            'up',
            '-d',
            service,
        ]
    )


def _is_docker_gate_running(
    root: Path,
    *,
    compose_relative: Path,
    project_name: str,
    service: str,
    env_file_resolver: Callable[[Path], Optional[Path]],
    run_capture: Callable[..., Tuple[int, str, str]],
) -> bool:
    """Return whether one Docker gate service is already running."""
    code, stdout, _stderr = run_capture(
        [
            *_compose_base_command(
                root,
                compose_relative=compose_relative,
                project_name=project_name,
                env_file_resolver=env_file_resolver,
            ),
            'ps',
            '--status',
            'running',
            '--services',
        ],
        cwd=root,
    )
    if code != 0:
        return False
    services = {(line or '').strip() for line in stdout.splitlines()}
    return service in services


def _prune_dangling_gate_images(
    root: Path,
    *,
    project_name: str,
    run_command: Callable[..., int],
    stderr: TextIO,
) -> int:
    """Prune dangling images for one compose project."""
    code = run_command(
        [
            'docker',
            'image',
            'prune',
            '-f',
            '--filter',
            'dangling=true',
            '--filter',
            'label=com.docker.compose.project={0}'.format(project_name),
        ],
        cwd=root,
        capture=False,
    )
    if code != 0:
        stderr.write(
            'ERROR: Failed to prune dangling Docker images for project {0}.\n'.format(project_name)
        )
    return int(code)


def _ensure_docker_gate(  # noqa: PLR0913 - explicit docker gate orchestration inputs
    root: Path,
    *,
    allow_host_gates_env: str,
    docker_prune_env: str,
    compose_relative: Path,
    project_name: str,
    service: str,
    env_file_resolver: Callable[[Path], Optional[Path]],
    env_enabled: Callable[..., bool],
    run_command: Callable[..., int],
    run_capture: Callable[..., Tuple[int, str, str]],
    stderr: TextIO,
) -> int:
    """Ensure one Docker gate service is available for hook execution."""
    if shutil.which('docker') is None:
        stderr.write('ERROR: docker CLI is required for hook gates.\n')
        stderr.write(
            'Run: {0}\n'.format(
                _docker_gate_setup_hint(
                    root,
                    compose_relative=compose_relative,
                    project_name=project_name,
                    service=service,
                    env_file_resolver=env_file_resolver,
                )
            )
        )
        stderr.write(
            'Break-glass (host mode): set {0}=1 for this invocation.\n'.format(allow_host_gates_env)
        )
        return 2

    compose_path = _compose_path(root, compose_relative)
    if not compose_path.exists():
        stderr.write('ERROR: Missing compose file: {0}\n'.format(compose_path))
        return 2

    if _is_docker_gate_running(
        root,
        compose_relative=compose_relative,
        project_name=project_name,
        service=service,
        env_file_resolver=env_file_resolver,
        run_capture=run_capture,
    ):
        return 0

    up_code = run_command(
        [
            *_compose_base_command(
                root,
                compose_relative=compose_relative,
                project_name=project_name,
                env_file_resolver=env_file_resolver,
            ),
            'up',
            '-d',
            service,
        ],
        cwd=root,
        capture=False,
    )
    if up_code != 0:
        stderr.write('ERROR: Failed to start docker dev gate service.\n')
        stderr.write(
            'Run manually: {0}\n'.format(
                _docker_gate_setup_hint(
                    root,
                    compose_relative=compose_relative,
                    project_name=project_name,
                    service=service,
                    env_file_resolver=env_file_resolver,
                )
            )
        )
        return int(up_code)
    if not env_enabled(docker_prune_env, default=False):
        return 0
    return _prune_dangling_gate_images(
        root,
        project_name=project_name,
        run_command=run_command,
        stderr=stderr,
    )


def _filtered_docker_env(
    env: Optional[Dict[str, str]],
    env_blocklist: Iterable[str],
) -> Dict[str, str]:
    """Return forwarded Docker env entries after applying one blocklist."""
    if not env:
        return {}
    blocked = {str(item).strip().upper() for item in env_blocklist if str(item).strip()}
    forwarded: Dict[str, str] = {}
    for key in sorted(env):
        token = str(key or '').strip()
        if not token or token.upper() in blocked:
            continue
        value = str(env[key] or '').strip()
        if not value:
            continue
        forwarded[token] = value
    return forwarded


def _docker_env_args(env: Optional[Dict[str, str]], env_blocklist: Iterable[str]) -> List[str]:
    """Build docker ``-e`` args from one environment mapping."""
    args: List[str] = []
    for key, value in _filtered_docker_env(env, env_blocklist).items():
        args.extend(['-e', '{0}={1}'.format(key, value)])
    return args


def _docker_shadow_exec_runtime():
    """Load the shared docker-shadow host runtime lazily for direct hook execution."""
    from scripts.run import docker_shadow_exec_host

    return docker_shadow_exec_host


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
    """Build the host-side shadow execution wrapper command."""
    wrapper = [
        python_executable,
        '-m',
        module_name,
        '--service',
        service,
        '--sync-back',
        sync_back,
    ]
    if shadow_root:
        wrapper.extend(['--shadow-root', str(shadow_root)])
    if reuse_shadow_root:
        wrapper.append('--reuse-shadow-root')
    if refresh_shadow_root:
        wrapper.append('--refresh-shadow-root')
    for key, value in sorted(_sanitize_shadow_env(env).items()):
        wrapper.extend(['--env', '{0}={1}'.format(key, value)])
    wrapper.append('--')
    wrapper.extend(list(command))
    return wrapper


def _docker_shadow_admin_command(
    *,
    action: str,
    python_executable: str,
    module_name: str,
    service: str,
    shadow_root: str,
    env: Optional[Dict[str, str]] = None,
) -> List[str]:
    """Build one host-side shadow lifecycle wrapper command."""
    action_name = str(action or '').strip().lower()
    if action_name not in {'prepare', 'cleanup'}:
        message = 'Unsupported docker shadow lifecycle action: {0}'.format(action)
        raise ValueError(message)
    wrapper = [
        python_executable,
        '-m',
        module_name,
        '--service',
        service,
        '--shadow-root',
        str(shadow_root),
    ]
    for key, value in sorted(_sanitize_shadow_env(env).items()):
        wrapper.extend(['--env', '{0}={1}'.format(key, value)])
    wrapper.append('--prepare-only' if action_name == 'prepare' else '--cleanup-only')
    return wrapper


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
    """Run one shadowed Docker gate command directly without a wrapper Python process."""
    runtime = _docker_shadow_exec_runtime()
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
    runtime = _docker_shadow_exec_runtime()
    return runtime._run_host_shadow_result(
        root,
        service=service,
        command=command,
        env=env,
        sync_back=sync_back,
        shadow_root=shadow_root,
        reuse_shadow_root=reuse_shadow_root,
        refresh_shadow_root=refresh_shadow_root,
        result_runner=result_runner,
    )


def _prepare_docker_shadow(
    root: Path,
    *,
    service: str,
    shadow_root: str,
    env: Optional[Dict[str, str]] = None,
) -> int:
    """Materialize one explicit reusable Docker shadow root directly."""
    runtime = _docker_shadow_exec_runtime()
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
    runtime = _docker_shadow_exec_runtime()
    return int(
        runtime._cleanup_host_shadow(
            root,
            service=service,
            shadow_root=shadow_root,
        )
    )


def _resolve_docker_gate_container_id(
    root: Path,
    *,
    compose_relative: Path,
    project_name: str,
    service: str,
    env_file_resolver: Callable[[Path], Optional[Path]],
    run_capture: Callable[..., Tuple[int, str, str]],
) -> str:
    """Resolve the running container id for one Docker gate service."""
    return _resolve_compose_service_container_id(
        root=root,
        compose_base_command=_compose_base_command(
            root,
            compose_relative=compose_relative,
            project_name=project_name,
            env_file_resolver=env_file_resolver,
        ),
        service_name=service,
        project_name=project_name,
        run_capture=run_capture,
    )


def _docker_gate_exec_command(
    root: Path,
    command: Sequence[str],
    *,
    env: Optional[Dict[str, str]],
    env_blocklist: Iterable[str],
    compose_relative: Path,
    project_name: str,
    service: str,
    env_file_resolver: Callable[[Path], Optional[Path]],
    run_capture: Callable[..., Tuple[int, str, str]],
) -> List[str]:
    """Build the fastest available exec command for one running Docker gate service."""
    filtered_env = _filtered_docker_env(env, env_blocklist)
    container_id = _resolve_docker_gate_container_id(
        root,
        compose_relative=compose_relative,
        project_name=project_name,
        service=service,
        env_file_resolver=env_file_resolver,
        run_capture=run_capture,
    )
    if container_id:
        return _build_docker_exec_command(
            container_id=container_id,
            command=command,
            env=filtered_env,
        )
    return [
        *_compose_base_command(
            root,
            compose_relative=compose_relative,
            project_name=project_name,
            env_file_resolver=env_file_resolver,
        ),
        'exec',
        '-T',
        *_docker_env_args(filtered_env, ()),
        service,
        *list(command),
    ]


def _run_in_docker_gate(
    root: Path,
    command: Sequence[str],
    *,
    env: Optional[Dict[str, str]],
    env_blocklist: Iterable[str],
    compose_relative: Path,
    project_name: str,
    service: str,
    env_file_resolver: Callable[[Path], Optional[Path]],
    run_command: Callable[..., int],
    run_capture: Callable[..., Tuple[int, str, str]],
) -> int:
    """Run one command inside the Docker gate service."""
    return int(
        run_command(
            _docker_gate_exec_command(
                root,
                command,
                env=env,
                env_blocklist=env_blocklist,
                compose_relative=compose_relative,
                project_name=project_name,
                service=service,
                env_file_resolver=env_file_resolver,
                run_capture=run_capture,
            ),
            cwd=root,
            capture=False,
        )
    )


def _run_in_docker_gate_capture(
    root: Path,
    command: Sequence[str],
    *,
    env: Optional[Dict[str, str]],
    env_blocklist: Iterable[str],
    compose_relative: Path,
    project_name: str,
    service: str,
    env_file_resolver: Callable[[Path], Optional[Path]],
    run_capture: Callable[..., Tuple[int, str, str]],
) -> Tuple[int, str, str]:
    """Run one command inside the Docker gate service and capture output."""
    return run_capture(
        _docker_gate_exec_command(
            root,
            command,
            env=env,
            env_blocklist=env_blocklist,
            compose_relative=compose_relative,
            project_name=project_name,
            service=service,
            env_file_resolver=env_file_resolver,
            run_capture=run_capture,
        ),
        cwd=root,
    )


def _docker_python_cache_path(root: Path, cache_relative: Path) -> Path:
    """Return the cache path for Docker Python executable probing."""
    return root / cache_relative


def _load_cached_docker_python(root: Path, cache_relative: Path) -> str:
    """Load a cached Docker Python executable candidate when present."""
    path = _docker_python_cache_path(root, cache_relative)
    try:
        return load_stdlib_text_module().read_text(path, encoding='utf-8').strip()
    except OSError:
        return ''


def _store_cached_docker_python(
    root: Path,
    cache_relative: Path,
    candidate: str,
    candidates: Sequence[str],
) -> None:
    """Persist a validated Docker Python executable candidate."""
    if candidate not in candidates:
        return
    path = _docker_python_cache_path(root, cache_relative)
    load_stdlib_text_module().write_text(
        path,
        candidate,
        encoding='utf-8',
        newline='\n',
        ensure_parent=True,
    )


def _resolve_docker_python(
    root: Path,
    *,
    candidates: Sequence[str],
    cache_relative: Path,
    probe_capture: Callable[[Path, Sequence[str]], Tuple[int, str, str]],
) -> str:
    """Resolve an available Python executable inside the Docker gate service."""
    cached = _load_cached_docker_python(root, cache_relative)
    ordered = [cached] if cached else []
    ordered.extend(candidate for candidate in candidates if candidate and candidate != cached)
    for candidate in ordered:
        code, _stdout, _stderr = probe_capture(root, [candidate, '--version'])
        if code == 0:
            _store_cached_docker_python(root, cache_relative, candidate, candidates)
            return candidate
    return cached or 'python'
