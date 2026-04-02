"""Docker service orchestration for autonomy runtime operations.

Responsibility: Provide status, startup, readiness, and service resolution helpers.
Usage: Import from Docker autonomy runtime orchestration code and targeted tests.
Boundary: Focuses on Docker service state and lifecycle support only.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
import time
from pathlib import Path
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

from di_effect_tooling.repo._autonomy_runtime_docker_common import _coerce_int
from di_effect_tooling.repo._autonomy_runtime_docker_common import (
    _collect_single_docker_service_status,
)
from di_effect_tooling.repo._autonomy_runtime_docker_common import _compose_base_args
from di_effect_tooling.repo._autonomy_runtime_docker_common import _docker_service_running
from di_effect_tooling.repo._autonomy_runtime_docker_common import _parse_orphans
from di_effect_tooling.repo._autonomy_runtime_docker_common import _required_services_ready
from di_effect_tooling.repo._autonomy_runtime_docker_common import _safe_run_command
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_GATE_AUX_SERVICES

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'collect_docker_runtime_status',
    'docker_up_runtime',
    'resolve_required_services',
    'wait_for_required_services_ready',
    'wait_for_runtime_exec_ready',
]

# ============================================================================
# Public API
# ============================================================================


def collect_docker_runtime_status(
    *,
    service_name: str,
    required_services: Sequence[str],
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Collect Docker runtime status for the primary service and required services.

    Args:
        service_name (str): Primary runtime service name.
        required_services (Sequence[str]): Required Docker services for the runtime.
        compose_file (Path): Compose file path.
        env_file (Optional[Path]): Optional compose env-file path.
        project_name (str): Docker compose project name.
        timeout_seconds (int): Timeout applied to Docker status commands.

    Returns:
        Dict[str, object]: Normalized Docker status payload.
    """
    normalized_required_services = resolve_required_services(
        primary_service=service_name,
        raw=required_services,
    )
    status = {
        'service_name': service_name,
        'container_name': '',
        'container_id': '',
        'compose_file': str(compose_file),
        'exists': False,
        'running': False,
        'healthy': False,
        'state_status': 'missing',
        'health_status': 'unknown',
        'orphan_containers': [],
        'compose_ps': '',
        'required_services': list(normalized_required_services),
        'service_statuses': {},
        'all_required_running': False,
        'all_required_healthy': False,
        'missing_required_services': [],
        'non_running_required_services': [],
        'unhealthy_required_services': [],
    }
    compose_ps = _safe_run_command(
        [
            *_compose_base_args(
                compose_file=compose_file,
                env_file=env_file,
                project_name=project_name,
            ),
            'ps',
            '--all',
        ],
        timeout_seconds=timeout_seconds,
    )
    output = str(compose_ps.get('stdout') or '')
    status['compose_ps'] = output.strip()
    if _coerce_int(compose_ps.get('returncode', 1), default=1) == 0:
        status['orphan_containers'] = _parse_orphans(output)

    service_statuses: Dict[str, Dict[str, object]] = {}
    for required_service in normalized_required_services:
        service_statuses[required_service] = _collect_single_docker_service_status(
            service_name=required_service,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout_seconds,
        )

    primary_status = service_statuses.get(service_name) or _collect_single_docker_service_status(
        service_name=service_name,
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        timeout_seconds=timeout_seconds,
    )
    status.update(
        {
            'container_name': str(primary_status.get('container_name') or ''),
            'container_id': str(primary_status.get('container_id') or ''),
            'exists': bool(primary_status.get('exists')),
            'state_status': str(primary_status.get('state_status') or 'missing'),
            'health_status': str(primary_status.get('health_status') or 'unknown'),
            'service_statuses': service_statuses,
        }
    )

    missing_required = [
        name for name, row in service_statuses.items() if not bool(row.get('exists'))
    ]
    non_running_required = [
        name for name, row in service_statuses.items() if not bool(row.get('running'))
    ]
    unhealthy_required = [
        name for name, row in service_statuses.items() if not bool(row.get('healthy'))
    ]
    status['missing_required_services'] = missing_required
    status['non_running_required_services'] = non_running_required
    status['unhealthy_required_services'] = unhealthy_required
    status['all_required_running'] = bool(service_statuses) and not non_running_required
    status['all_required_healthy'] = bool(service_statuses) and not unhealthy_required
    status['running'] = bool(status['all_required_running'])
    status['healthy'] = bool(status['all_required_healthy'])
    return status


def docker_up_runtime(
    *,
    root: Path,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    service_names: Sequence[str],
    build: bool,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Start the Docker runtime and run post-start cleanup.

    Args:
        root (Path): Repository root for command execution.
        compose_file (Path): Compose file path.
        env_file (Optional[Path]): Optional compose env-file path.
        project_name (str): Docker compose project name.
        service_names (Sequence[str]): Docker services to start.
        build (bool): Whether to rebuild images during startup.
        timeout_seconds (int): Timeout applied to Docker commands.

    Returns:
        Dict[str, object]: Normalized startup payload.
    """
    normalized_services = [str(name).strip() for name in service_names if str(name).strip()]
    if not normalized_services:
        return {
            'exit_code': 1,
            'issues': ['docker_services_missing'],
            'command': [],
            'stdout': '',
            'stderr': 'No docker services provided for startup.',
        }
    command = [
        *_compose_base_args(
            compose_file=compose_file, env_file=env_file, project_name=project_name
        ),
        'up',
        '-d',
        '--remove-orphans',
    ]
    if build:
        command.append('--build')
    command.extend(normalized_services)
    result = _safe_run_command(command, cwd=root, timeout_seconds=timeout_seconds)
    code = _coerce_int(result.get('returncode', 1), default=1)
    payload = {
        'exit_code': code,
        'issues': [] if code == 0 else ['docker_compose_up_failed'],
        'command': command,
        'stdout': result.get('stdout', ''),
        'stderr': result.get('stderr', ''),
    }
    if code == 0:
        prune = _safe_run_command(
            [
                sys.executable,
                '-m',
                'scripts.maintenance.prune_autonomy_dangling_images',
                '--mode',
                'prune',
                '--project-name',
                project_name,
            ],
            cwd=root,
            timeout_seconds=timeout_seconds,
        )
        payload['post_up_prune'] = prune
        if _coerce_int(prune.get('returncode', 1), default=1) != 0:
            payload['exit_code'] = 1
            payload['issues'] = ['docker_post_up_image_prune_failed']
    return payload


def resolve_required_services(*, primary_service: str, raw: object) -> List[str]:
    """Resolve the canonical Docker-first required-services list.

    Args:
        primary_service (str): Primary runtime service name.
        raw (object): Raw user/profile required-services value.

    Returns:
        List[str]: Ordered, de-duplicated required Docker services.
    """
    candidates: List[str] = []
    if isinstance(raw, str):
        candidates.extend(token.strip() for token in raw.split(','))
    elif isinstance(raw, (list, tuple, set)):
        for item in raw:
            candidates.extend(str(item).strip().split(','))
    if not candidates:
        candidates = list(AUTONOMY_GATE_AUX_SERVICES)

    ordered: List[str] = []

    def _append(name: str) -> None:
        normalized = str(name).strip()
        if not normalized:
            return
        if normalized not in ordered:
            ordered.append(normalized)

    _append(primary_service)
    for item in candidates:
        _append(item)
    for gate_service in AUTONOMY_GATE_AUX_SERVICES:
        _append(gate_service)
    return ordered


def wait_for_runtime_exec_ready(
    *,
    service_name: str,
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Poll until the runtime service is ready for `docker compose exec`.

    Args:
        service_name (str): Runtime service name.
        compose_file (Path): Compose file path.
        env_file (Optional[Path]): Optional compose env-file path.
        project_name (str): Docker compose project name.
        timeout_seconds (int): Maximum time to wait.

    Returns:
        Dict[str, object]: Readiness payload with the last observed status.
    """
    timeout = max(1, int(timeout_seconds))
    deadline = time.monotonic() + float(timeout)
    last_status: Dict[str, object] = {}
    while True:
        last_status = collect_docker_runtime_status(
            service_name=service_name,
            required_services=[service_name],
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout,
        )
        if _docker_service_running(last_status, service_name):
            return {'ready': True, 'status': last_status}
        if time.monotonic() >= deadline:
            break
        time.sleep(2.0)
    return {'ready': False, 'status': last_status}


def wait_for_required_services_ready(
    *,
    service_name: str,
    required_services: Sequence[str],
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    timeout_seconds: int,
    require_healthy: bool,
) -> Dict[str, object]:
    """Poll until required Docker services satisfy readiness constraints.

    Args:
        service_name (str): Primary runtime service name.
        required_services (Sequence[str]): Required Docker services to observe.
        compose_file (Path): Compose file path.
        env_file (Optional[Path]): Optional compose env-file path.
        project_name (str): Docker compose project name.
        timeout_seconds (int): Maximum time to wait.
        require_healthy (bool): Whether health checks must also pass.

    Returns:
        Dict[str, object]: Readiness payload with the last observed status.
    """
    timeout = max(1, int(timeout_seconds))
    deadline = time.monotonic() + float(timeout)
    last_status: Dict[str, object] = {}
    while True:
        last_status = collect_docker_runtime_status(
            service_name=service_name,
            required_services=required_services,
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
            timeout_seconds=timeout,
        )
        if _required_services_ready(status=last_status, require_healthy=require_healthy):
            return {'ready': True, 'status': last_status}
        if time.monotonic() >= deadline:
            break
        time.sleep(2.0)
    return {'ready': False, 'status': last_status}
