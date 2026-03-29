"""Internal helpers for Docker-first autonomy runtime operations.

Responsibility: Provide private command and status helpers for Docker autonomy runtime flows.
Usage: Import from `di_effect_tooling.repo.autonomy_runtime_docker` only.
Boundary: Internal support module; does not define canonical public runtime APIs.
"""

# ============================================================================
# Imports
# ============================================================================

import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.process.commands import run_command


def _collect_single_docker_service_status(
    *,
    service_name: str,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Collect Docker runtime status for one compose service.

    Args:
        service_name (str): Compose service name.
        compose_file (Path): Compose file path.
        env_file (Optional[Path]): Optional compose env-file path.
        project_name (str): Docker compose project name.
        timeout_seconds (int): Timeout applied to Docker commands.

    Returns:
        Dict[str, object]: Normalized service status payload.
    """
    service_status = {
        'service_name': service_name,
        'container_name': '',
        'container_id': '',
        'exists': False,
        'running': False,
        'healthy': False,
        'state_status': 'missing',
        'health_status': 'unknown',
    }
    container_id_probe = _safe_run_command(
        [
            *_compose_base_args(
                compose_file=compose_file,
                env_file=env_file,
                project_name=project_name,
            ),
            'ps',
            '--all',
            '-q',
            service_name,
        ],
        timeout_seconds=timeout_seconds,
    )
    if _coerce_int(container_id_probe.get('returncode', 1), default=1) != 0:
        return service_status

    container_ids = [
        line.strip()
        for line in str(container_id_probe.get('stdout') or '').splitlines()
        if line.strip()
    ]
    if not container_ids:
        return service_status

    container_id = container_ids[0]
    service_status['container_id'] = container_id

    name_probe = _safe_run_command(
        ['docker', 'inspect', container_id, '--format', '{{.Name}}'],
        timeout_seconds=timeout_seconds,
    )
    if _coerce_int(name_probe.get('returncode', 1), default=1) == 0:
        service_status['container_name'] = str(name_probe.get('stdout') or '').strip().lstrip('/')

    inspect = _safe_run_command(
        ['docker', 'inspect', container_id, '--format', '{{json .State}}'],
        timeout_seconds=timeout_seconds,
    )
    if _coerce_int(inspect.get('returncode', 1), default=1) != 0:
        return service_status

    raw = str(inspect.get('stdout') or '').strip()
    try:
        payload = json.loads(raw) if raw else {}
    except ValueError:
        payload = {}
    running = bool(payload.get('Running'))
    health = payload.get('Health') or {}
    health_status = str(health.get('Status') or 'none')
    service_status.update(
        {
            'exists': True,
            'running': running,
            'healthy': running and health_status in {'healthy', 'none'},
            'state_status': str(payload.get('Status') or ('running' if running else 'unknown')),
            'health_status': health_status,
        }
    )
    return service_status


def _docker_ci_not_checked(
    *,
    reason: str,
    extras: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    """Build a normalized Docker CI-toolchain probe failure payload.

    Args:
        reason (str): Failure reason identifier.
        extras (Optional[Dict[str, object]]): Optional extra payload fields.

    Returns:
        Dict[str, object]: Canonical not-checked payload.
    """
    payload: Dict[str, object] = {
        'checked': False,
        'reason': reason,
        'ci_emulation_ready': False,
        'availability': {},
    }
    if isinstance(extras, dict):
        payload.update(extras)
    return payload


def _parse_orphans(output: str) -> List[str]:
    """Parse Docker compose ps output for orphan hints.

    Args:
        output (str): Raw `docker compose ps --all` output.

    Returns:
        List[str]: Orphan-related output rows.
    """
    rows: List[str] = []
    for raw in str(output).splitlines():
        if 'orphan' in raw.lower() and raw.strip():
            rows.append(raw.strip())
    return rows


def _docker_down(
    *,
    root: Path,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Stop the Docker runtime.

    Args:
        root (Path): Repository root for command execution.
        compose_file (Path): Compose file path.
        env_file (Optional[Path]): Optional compose env-file path.
        project_name (str): Docker compose project name.
        timeout_seconds (int): Timeout applied to Docker commands.

    Returns:
        Dict[str, object]: Normalized shutdown payload.
    """
    command = [
        *_compose_base_args(
            compose_file=compose_file, env_file=env_file, project_name=project_name
        ),
        'down',
        '--remove-orphans',
    ]
    result = _safe_run_command(command, cwd=root, timeout_seconds=timeout_seconds)
    code = _coerce_int(result.get('returncode', 1), default=1)
    return {
        'exit_code': code,
        'issues': [] if code == 0 else ['docker_compose_down_failed'],
        'command': command,
        'stdout': result.get('stdout', ''),
        'stderr': result.get('stderr', ''),
    }


def _docker_exec_autonomy_service(
    *,
    root: Path,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    service_name: str,
    timeout_seconds: int,
    action: str,
    args: SimpleNamespace,
) -> Dict[str, object]:
    """Execute `manage_autonomy_service` inside the runtime service.

    Args:
        root (Path): Repository root for command execution.
        compose_file (Path): Compose file path.
        env_file (Optional[Path]): Optional compose env-file path.
        project_name (str): Docker compose project name.
        service_name (str): Runtime service name.
        timeout_seconds (int): Timeout applied to Docker commands.
        action (str): Service action to execute.
        args (SimpleNamespace): Parsed CLI/runtime arguments.

    Returns:
        Dict[str, object]: Normalized exec payload.
    """
    command = [
        *_compose_base_args(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
        ),
        'exec',
        '-T',
        service_name,
        'python',
        '-m',
        'scripts.maintenance.manage_autonomy_service',
        action,
        '--max-heartbeat-age-seconds',
        str(int(args.max_heartbeat_age_seconds)),
        '--force' if bool(args.force) else '--no-force',
    ]
    if bool(args.require_running):
        command.append('--require-running')
    if bool(args.require_healthy):
        command.append('--require-healthy')
    if bool(args.require_orphan_free):
        command.append('--require-orphan-free')
    else:
        command.append('--allow-orphans')
    if bool(args.require_startup):
        command.append('--require-startup')
    if bool(args.strict_audit):
        command.append('--strict-audit')
    if bool(args.cleanup_mcp):
        command.append('--cleanup-mcp')

    result = _safe_run_command(command, cwd=root, timeout_seconds=timeout_seconds)
    return {
        'exit_code': _coerce_int(result.get('returncode', 1), default=1),
        'command': command,
        'stdout': result.get('stdout', ''),
        'stderr': result.get('stderr', ''),
    }


def _compose_base_args(
    *, compose_file: Path, env_file: Optional[Path], project_name: str
) -> List[str]:
    """Build Docker compose base args.

    Args:
        compose_file (Path): Compose file path.
        env_file (Optional[Path]): Optional compose env-file path.
        project_name (str): Docker compose project name.

    Returns:
        List[str]: Base Docker compose command tokens.
    """
    args = ['docker', 'compose', '--project-name', project_name, '-f', str(compose_file)]
    if env_file is not None and env_file.exists():
        args.extend(['--env-file', str(env_file)])
    return args


def _docker_service_running(status: Dict[str, object], service_name: str) -> bool:
    """Return whether one compose service is running.

    Args:
        status (Dict[str, object]): Docker status payload.
        service_name (str): Compose service name.

    Returns:
        bool: True when the service is running.
    """
    services = status.get('service_statuses')
    if not isinstance(services, dict):
        return bool(status.get('running'))
    payload = services.get(service_name)
    if not isinstance(payload, dict):
        return False
    return bool(payload.get('running'))


def _required_services_ready(*, status: Dict[str, object], require_healthy: bool) -> bool:
    """Return whether required services satisfy running and health constraints.

    Args:
        status (Dict[str, object]): Docker status payload.
        require_healthy (bool): Whether health checks must also pass.

    Returns:
        bool: True when required services satisfy the requested constraints.
    """
    if not bool(status.get('all_required_running')):
        return False
    return not (require_healthy and not bool(status.get('all_required_healthy')))


def _coerce_int(value: object, default: int = 0) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return default
    return default


def _safe_run_command(
    command: List[str],
    *,
    cwd: Optional[Path] = None,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Run a subprocess safely and capture output.

    Args:
        command (List[str]): Command tokens to execute.
        cwd (Optional[Path]): Optional working directory override.
        timeout_seconds (int): Timeout applied to the subprocess.

    Returns:
        Dict[str, object]: Normalized subprocess result payload.
    """
    try:
        result = run_command(
            command,
            cwd=cwd,
            capture_output=True,
            check=False,
            timeout=float(timeout_seconds),
        )
    except OSError as exc:
        return {'returncode': 127, 'stdout': '', 'stderr': str(exc)}
    except ValueError as exc:
        return {'returncode': 2, 'stdout': '', 'stderr': str(exc)}
    except subprocess.TimeoutExpired as exc:
        return {
            'returncode': 124,
            'stdout': str(exc.stdout or ''),
            'stderr': str(exc.stderr or ''),
        }
    return {
        'returncode': int(result.returncode),
        'stdout': str(result.stdout or ''),
        'stderr': str(result.stderr or ''),
    }
