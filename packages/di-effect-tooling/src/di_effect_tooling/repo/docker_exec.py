"""Docker exec helpers for tracked compose services.

Responsibility: resolve running compose service containers and build fast host-side exec commands.
Usage: import from hook or runtime code that already owns compose startup and shadow orchestration.
Boundary: pure command and output normalization helpers; callers provide process execution.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence
from typing import Tuple
from typing import Union

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'build_docker_exec_command',
    'build_host_exec_builder',
    'build_host_exec_command',
    'normalize_command_output',
    'resolve_compose_service_container_id',
]

# ============================================================================
# Types and Constants
# ============================================================================

CapturePayload = Union[str, bytes]
RunCapture = Callable[..., Tuple[int, CapturePayload, CapturePayload]]

# ============================================================================
# Public API
# ============================================================================


def normalize_command_output(raw: object) -> str:
    """Return normalized text from one subprocess stdout/stderr payload.

    Args:
        raw (object): Raw subprocess stdout/stderr payload.

    Returns:
        str: Decoded text payload.
    """
    if raw is None:
        return ''
    if isinstance(raw, bytes):
        return raw.decode('utf-8', errors='replace')
    return str(raw)


def resolve_compose_service_container_id(
    *,
    root: Path,
    compose_base_command: Sequence[str],
    service_name: str,
    project_name: str = '',
    run_capture: RunCapture,
) -> str:
    """Resolve the first running container id for one compose service.

    Args:
        root (Path): Repository root for command execution.
        compose_base_command (Sequence[str]): Canonical compose base command.
        service_name (str): Compose service name.
        project_name (str): Optional compose project name for direct Docker lookup.
        run_capture (RunCapture): Capture runner returning ``(code, stdout, stderr)``.

    Returns:
        str: First resolved container id or an empty string.
    """
    if str(project_name or '').strip():
        code, stdout, _stderr = run_capture(
            _running_compose_container_query(project_name, service_name),
            cwd=root,
        )
        if int(code) == 0:
            lines = [
                line.strip()
                for line in normalize_command_output(stdout).splitlines()
                if line.strip()
            ]
            if lines:
                return lines[0]
    code, stdout, _stderr = run_capture(
        [*list(compose_base_command), 'ps', '-q', str(service_name)],
        cwd=root,
    )
    if int(code) != 0:
        return ''
    lines = [line.strip() for line in normalize_command_output(stdout).splitlines() if line.strip()]
    return lines[0] if lines else ''


def build_docker_exec_command(
    *,
    container_id: str,
    command: Sequence[str],
    env: Optional[Dict[str, str]] = None,
    stdin_open: bool = False,
    workdir: str = '',
) -> List[str]:
    """Build one direct ``docker exec`` command for a known container id.

    Args:
        container_id (str): Running container id.
        command (Sequence[str]): Command tokens to execute inside the container.
        env (Optional[Dict[str, str]]): Optional environment variables for ``docker exec``.
        stdin_open (bool): Whether to pass ``-i`` to keep stdin open.
        workdir (str): Optional container working directory.

    Returns:
        List[str]: Direct ``docker exec`` argument vector.
    """
    exec_command = ['docker', 'exec']
    if stdin_open:
        exec_command.append('-i')
    if str(workdir or '').strip():
        exec_command.extend(['-w', str(workdir).strip()])
    for key in sorted(env or {}):
        token = str(key or '').strip()
        value = str((env or {}).get(key, '') or '').strip()
        if not token or not value:
            continue
        exec_command.extend(['-e', '{0}={1}'.format(token, value)])
    exec_command.append(str(container_id))
    exec_command.extend(list(command))
    return exec_command


def build_host_exec_command(
    *,
    compose_base_command: Sequence[str],
    service_name: str,
    command: Sequence[str],
    env: Optional[Dict[str, str]] = None,
    container_id: str = '',
    stdin_open: bool = False,
    workdir: str = '',
) -> List[str]:
    """Build the fastest available host-side command for one gate-container exec.

    Args:
        compose_base_command (Sequence[str]): Canonical compose base command.
        service_name (str): Compose service name.
        command (Sequence[str]): Command tokens to execute.
        env (Optional[Dict[str, str]]): Optional environment variables for the exec command.
        container_id (str): Optional pre-resolved running container id.
        stdin_open (bool): Whether stdin should stay open for streaming input.
        workdir (str): Optional container working directory.

    Returns:
        List[str]: Host-side command vector using direct Docker exec when possible.
    """
    if str(container_id or '').strip():
        return build_docker_exec_command(
            container_id=container_id,
            command=command,
            env=env,
            stdin_open=stdin_open,
            workdir=workdir,
        )
    exec_command = [*list(compose_base_command), 'exec', '-T']
    if str(workdir or '').strip():
        exec_command.extend(['-w', str(workdir).strip()])
    for key in sorted(env or {}):
        value = str((env or {}).get(key, '') or '')
        if not value:
            continue
        exec_command.extend(['-e', '{0}={1}'.format(key, value)])
    exec_command.append(str(service_name))
    exec_command.extend(list(command))
    return exec_command


def build_host_exec_builder(
    *,
    compose_base_command: Sequence[str],
    service_name: str,
    container_id: str = '',
) -> Callable[..., List[str]]:
    """Return one reusable host-side exec builder bound to one gate container.

    Args:
        compose_base_command (Sequence[str]): Canonical compose base command.
        service_name (str): Compose service name.
        container_id (str): Optional pre-resolved running container id.

    Returns:
        Callable[..., List[str]]: Builder accepting ``command``, ``env``, ``stdin_open``,
            and ``workdir``.
    """

    def _build(
        *,
        command: Sequence[str],
        env: Optional[Dict[str, str]] = None,
        stdin_open: bool = False,
        workdir: str = '',
    ) -> List[str]:
        """Build one host-side exec command from the bound container context.

        Args:
            command (Sequence[str]): Command tokens to execute.
            env (Optional[Dict[str, str]]): Optional environment variables for the exec command.
            stdin_open (bool): Whether stdin should stay open for streaming input.
            workdir (str): Optional container working directory.

        Returns:
            List[str]: Host-side command vector.
        """
        return build_host_exec_command(
            compose_base_command=compose_base_command,
            service_name=service_name,
            command=command,
            env=env,
            container_id=container_id,
            stdin_open=stdin_open,
            workdir=workdir,
        )

    return _build


# ============================================================================
# Private Helpers
# ============================================================================


def _running_compose_container_query(project_name: str, service_name: str) -> List[str]:
    """Return the direct Docker CLI query for one running compose container.

    Args:
        project_name (str): Compose project name to match.
        service_name (str): Compose service name to match.

    Returns:
        List[str]: Docker CLI argument vector for the running-container query.
    """
    return [
        'docker',
        'ps',
        '-q',
        '--filter',
        'label=com.docker.compose.project={0}'.format(str(project_name).strip()),
        '--filter',
        'label=com.docker.compose.service={0}'.format(str(service_name).strip()),
    ]
