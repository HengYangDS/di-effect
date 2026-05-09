"""Shared hook runtime coordination bindings."""

# ============================================================================
# Imports
# ============================================================================

import shutil
import subprocess
from functools import partial
from pathlib import Path
from typing import Any
from typing import Callable
from typing import List
from typing import Optional
from typing import TextIO
from typing import Tuple

import _hook.runtime.locking as hook_locking
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _DockerGateRuntimeConfig:
    """Configuration for one shared Docker gate startup check."""

    host_mode_hint: str
    compose_relative: Path
    project_name: str
    service: str
    env_file_resolver: Callable[[Path], Optional[Path]]
    run_command: Callable[..., int]
    run_capture: Callable[..., Tuple[int, str, str]]
    stderr: TextIO


@frozen
class _HookCoordinationBindings:
    """Bound shared hook coordination callables."""

    allow_host_gates: Callable[[], bool]
    ensure_docker_gate: Callable[[Path], int]
    git_ops_guard: Callable[..., Any]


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
            str(root / compose_relative),
        ]
    )
    return command


def _docker_gate_setup_hint(root: Path, *, config: _DockerGateRuntimeConfig) -> str:
    """Return the manual bootstrap command for one gate service."""
    return subprocess.list2cmdline(
        [
            *_compose_base_command(
                root,
                compose_relative=config.compose_relative,
                project_name=config.project_name,
                env_file_resolver=config.env_file_resolver,
            ),
            'up',
            '-d',
            config.service,
        ]
    )


def _is_docker_gate_running(root: Path, *, config: _DockerGateRuntimeConfig) -> bool:
    """Return whether one Docker gate service is already running."""
    code, stdout, _stderr = config.run_capture(
        [
            *_compose_base_command(
                root,
                compose_relative=config.compose_relative,
                project_name=config.project_name,
                env_file_resolver=config.env_file_resolver,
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
    return config.service in services


def _compose_up_command(root: Path, *, config: _DockerGateRuntimeConfig) -> List[str]:
    """Build the canonical compose up command for one gate service."""
    return [
        *_compose_base_command(
            root,
            compose_relative=config.compose_relative,
            project_name=config.project_name,
            env_file_resolver=config.env_file_resolver,
        ),
        'up',
        '-d',
        config.service,
    ]


def _start_docker_gate(root: Path, *, config: _DockerGateRuntimeConfig) -> int:
    """Start one Docker gate service and return the raw exit code."""
    return int(
        config.run_command(
            _compose_up_command(root, config=config),
            cwd=root,
            capture=False,
        )
    )


def _emit_setup_hint(
    root: Path,
    *,
    config: _DockerGateRuntimeConfig,
    prefix: str,
) -> None:
    """Emit one manual compose bootstrap hint."""
    config.stderr.write(f'{prefix}: {_docker_gate_setup_hint(root, config=config)}\n')


def _handle_missing_docker_cli(
    root: Path,
    *,
    config: _DockerGateRuntimeConfig,
) -> int:
    """Report a missing docker CLI with an actionable fallback hint."""
    config.stderr.write('ERROR: docker CLI is required for hook gates.\n')
    _emit_setup_hint(root, config=config, prefix='Run')
    config.stderr.write(
        f'Break-glass (host mode): set {config.host_mode_hint} for this invocation.\n'
    )
    return 2


def _handle_missing_compose_file(compose_path: Path, *, stderr: TextIO) -> int:
    """Report one missing compose file for Docker gate startup."""
    stderr.write(f'ERROR: Missing compose file: {compose_path}\n')
    return 2


def _handle_gate_start_failure(
    root: Path,
    *,
    config: _DockerGateRuntimeConfig,
    up_code: int,
) -> int:
    """Report a failed Docker gate startup and preserve the raw exit code."""
    config.stderr.write('ERROR: Failed to start docker dev gate service.\n')
    _emit_setup_hint(root, config=config, prefix='Run manually')
    return int(up_code)


def _ensure_docker_gate(
    root: Path,
    *,
    config: _DockerGateRuntimeConfig,
) -> int:
    """Ensure one Docker gate service is available for hook execution."""
    if shutil.which('docker') is None:
        return _handle_missing_docker_cli(root, config=config)

    compose_path = root / config.compose_relative
    if not compose_path.exists():
        return _handle_missing_compose_file(compose_path, stderr=config.stderr)

    if _is_docker_gate_running(root, config=config):
        return 0

    up_code = _start_docker_gate(root, config=config)
    if up_code != 0:
        return _handle_gate_start_failure(root, config=config, up_code=up_code)
    return 0


def _build_hook_coordination_bindings(
    *,
    docker_gate_config: _DockerGateRuntimeConfig,
    runtime_uses_host: Callable[[], bool],
    git_ops_guard_relative: Path,
    git_ops_guard_timeout_seconds: float,
    git_ops_guard_stale_seconds: float,
) -> _HookCoordinationBindings:
    """Return common hook-side coordination bindings for one hook runtime assembly."""
    return _HookCoordinationBindings(
        allow_host_gates=runtime_uses_host,
        ensure_docker_gate=partial(
            _ensure_docker_gate,
            config=docker_gate_config,
        ),
        git_ops_guard=partial(
            hook_locking._git_ops_guard,
            guard_relative=git_ops_guard_relative,
            timeout_seconds=git_ops_guard_timeout_seconds,
            stale_seconds=git_ops_guard_stale_seconds,
        ),
    )
