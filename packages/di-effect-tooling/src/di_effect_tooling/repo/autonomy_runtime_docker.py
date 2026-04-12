"""Docker-first autonomy runtime operations.

Responsibility: Execute Docker runtime lifecycle, readiness, and CI-emulation flows.
Usage: Import from CLI wrappers that manage autonomy runtime under Docker-first governance.
Boundary: Handles Docker command orchestration and status normalization only.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from types import SimpleNamespace
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional
from typing import Sequence

import di_effect_tooling.repo.autonomy_runtime_docker_services as docker_runtime_services
from di_effect_core.normalize.numbers import normalize_int
from di_effect_tooling.process.commands import find_executable
from di_effect_tooling.repo._autonomy_runtime_docker_common import _compose_base_args
from di_effect_tooling.repo._autonomy_runtime_docker_common import _docker_ci_not_checked
from di_effect_tooling.repo._autonomy_runtime_docker_common import _docker_down
from di_effect_tooling.repo._autonomy_runtime_docker_common import _docker_exec_autonomy_service
from di_effect_tooling.repo._autonomy_runtime_docker_common import _docker_service_running
from di_effect_tooling.repo._autonomy_runtime_docker_common import _safe_run_command
from di_effect_tooling.repo.docker_ci_toolchain_status import collect_docker_ci_toolchain_status
from di_effect_tooling.workflow.collections import dedupe_preserve_order

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'collect_docker_ci_toolchain_status_payload',
    'dispatch_docker_runtime_action',
    'probe_docker_runtime',
]

# ============================================================================
# Types and Constants
# ============================================================================

DockerActionHandler = Callable[[SimpleNamespace], Dict[str, object]]

# ============================================================================
# Public API
# ============================================================================


def dispatch_docker_runtime_action(  # noqa: PLR0913
    *,
    root: Path,
    action: str,
    compose_file: Path,
    env_file: Optional[Path],
    required_services: Sequence[str],
    project_name: str,
    service_name: str,
    timeout_seconds: int,
    build: bool,
    compose_available: bool,
    args: SimpleNamespace,
    runtime_requested: str,
) -> Dict[str, object]:
    """Dispatch one Docker runtime action.

    Args:
        root (Path): Repository root for command execution.
        action (str): Runtime action to execute.
        compose_file (Path): Compose file path.
        env_file (Optional[Path]): Optional compose env-file path.
        required_services (Sequence[str]): Required Docker services for the action.
        project_name (str): Docker compose project name.
        service_name (str): Primary runtime service name.
        timeout_seconds (int): Timeout applied to Docker commands.
        build (bool): Whether docker startup should rebuild images.
        compose_available (bool): Whether the compose plugin is available.
        args (SimpleNamespace): Parsed CLI/runtime arguments.
        runtime_requested (str): Requested runtime mode before fallback resolution.

    Returns:
        Dict[str, object]: Normalized runtime action payload.
    """
    context = _build_runtime_context(
        root=root,
        compose_file=compose_file,
        env_file=env_file,
        required_services=required_services,
        project_name=project_name,
        service_name=service_name,
        timeout_seconds=timeout_seconds,
        build=build,
        compose_available=compose_available,
        args=args,
        runtime_requested=runtime_requested,
    )
    preflight = _validate_docker_runtime_action(action=action, context=context)
    if preflight is not None:
        return preflight
    handler = _resolve_docker_action_handler(action)
    if handler is None:
        return {
            'exit_code': 1,
            'issues': ['unsupported_docker_runtime_action'],
            'details': {'action': action},
        }
    return handler(context)


def probe_docker_runtime(*, timeout_seconds: int) -> Dict[str, object]:
    """Probe Docker daemon and compose availability.

    Args:
        timeout_seconds (int): Timeout applied to each Docker probe command.

    Returns:
        Dict[str, object]: Normalized Docker availability payload.
    """
    docker_path = find_executable('docker')
    if not docker_path:
        return {
            'available': False,
            'compose_available': False,
            'reason': 'docker_not_found',
            'docker_path': '',
        }
    compose = _safe_run_command(['docker', 'compose', 'version'], timeout_seconds=timeout_seconds)
    compose_available = normalize_int(compose.get('returncode', 1), default=1) == 0
    info = _safe_run_command(['docker', 'info'], timeout_seconds=timeout_seconds)
    if normalize_int(info.get('returncode', 1), default=1) != 0:
        return {
            'available': False,
            'compose_available': compose_available,
            'reason': 'docker_daemon_unreachable',
            'docker_path': docker_path,
            'compose_stderr': compose.get('stderr', ''),
            'info_stderr': info.get('stderr', ''),
        }
    return {
        'available': True,
        'compose_available': compose_available,
        'reason': '' if compose_available else 'docker_compose_unavailable',
        'docker_path': docker_path,
        'compose_version': (str(compose.get('stdout') or '').strip() if compose_available else ''),
        'compose_stderr': str(compose.get('stderr') or ''),
    }


def collect_docker_ci_toolchain_status_payload(
    *,
    root: Path,
    runtime_selected: str,
    docker_status: Dict[str, object],
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    service_name: str,
    timeout_seconds: int,
) -> Dict[str, object]:
    """Collect Docker CI-emulation toolchain readiness.

    Args:
        root (Path): Repository root for command execution.
        runtime_selected (str): Selected runtime mode.
        docker_status (Dict[str, object]): Current Docker runtime status payload.
        compose_file (Path): Compose file path.
        env_file (Optional[Path]): Optional compose env-file path.
        project_name (str): Docker compose project name.
        service_name (str): Runtime service name.
        timeout_seconds (int): Timeout applied to Docker commands.

    Returns:
        Dict[str, object]: Normalized CI-emulation readiness payload.
    """
    return collect_docker_ci_toolchain_status(
        root=root,
        runtime_selected=runtime_selected,
        docker_status=docker_status,
        compose_file=compose_file,
        env_file=env_file,
        project_name=project_name,
        service_name=service_name,
        timeout_seconds=timeout_seconds,
        compose_base_args=_compose_base_args,
        safe_run_command=_safe_run_command,
        not_checked=_docker_ci_not_checked,
        dedupe_order=dedupe_preserve_order,
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _build_runtime_context(  # noqa: PLR0913
    *,
    root: Path,
    compose_file: Path,
    env_file: Optional[Path],
    required_services: Sequence[str],
    project_name: str,
    service_name: str,
    timeout_seconds: int,
    build: bool,
    compose_available: bool,
    args: SimpleNamespace,
    runtime_requested: str,
) -> SimpleNamespace:
    """Build one normalized runtime context namespace.

    Args:
        root (Path): Repository root for command execution.
        compose_file (Path): Compose file path.
        env_file (Optional[Path]): Optional compose env-file path.
        required_services (Sequence[str]): Required Docker services for the action.
        project_name (str): Docker compose project name.
        service_name (str): Primary runtime service name.
        timeout_seconds (int): Timeout applied to Docker commands.
        build (bool): Whether docker startup should rebuild images.
        compose_available (bool): Whether the compose plugin is available.
        args (SimpleNamespace): Parsed CLI/runtime arguments.
        runtime_requested (str): Requested runtime mode before fallback resolution.

    Returns:
        SimpleNamespace: Normalized runtime action context.
    """
    return SimpleNamespace(
        root=root,
        compose_file=compose_file,
        env_file=env_file,
        required_services=tuple(required_services),
        project_name=project_name,
        service_name=service_name,
        timeout_seconds=timeout_seconds,
        build=build,
        compose_available=compose_available,
        args=args,
        runtime_requested=runtime_requested,
    )


def _validate_docker_runtime_action(
    *, action: str, context: SimpleNamespace
) -> Optional[Dict[str, object]]:
    """Validate compose prerequisites for one Docker runtime action.

    Args:
        action (str): Runtime action to execute.
        context (SimpleNamespace): Normalized runtime action context.

    Returns:
        Optional[Dict[str, object]]: Validation failure payload, if any.
    """
    if not context.compose_file.exists():
        return {
            'exit_code': 1,
            'issues': ['compose_file_missing'],
            'details': {
                'compose_file': str(context.compose_file),
                'requested_runtime': context.runtime_requested,
            },
        }
    if action in {'start', 'stop', 'restart', 'recover'} and not context.compose_available:
        return {
            'exit_code': 1,
            'issues': ['docker_compose_unavailable_for_lifecycle_action'],
            'details': {'action': action, 'requested_runtime': context.runtime_requested},
        }
    return None


def _resolve_docker_action_handler(action: str) -> Optional[DockerActionHandler]:
    """Return the action handler for one Docker runtime verb.

    Args:
        action (str): Runtime action to execute.

    Returns:
        Optional[DockerActionHandler]: Callable handler for the action, or None when unsupported.
    """
    return {
        'doctor': _handle_doctor_action,
        'reap-orphans': _handle_reap_orphans_action,
        'recover': _handle_recover_action,
        'restart': _handle_restart_action,
        'start': _handle_start_action,
        'status': _handle_status_action,
        'stop': _handle_stop_action,
    }.get(action)


def _run_docker_down(*, context: SimpleNamespace) -> Dict[str, object]:
    """Stop the Docker compose project for the current context.

    Args:
        context (SimpleNamespace): Normalized runtime action context.

    Returns:
        Dict[str, object]: Docker shutdown payload.
    """
    return _docker_down(
        root=context.root,
        compose_file=context.compose_file,
        env_file=context.env_file,
        project_name=context.project_name,
        timeout_seconds=context.timeout_seconds,
    )


def _run_inner_runtime_action(*, context: SimpleNamespace, action: str) -> Dict[str, object]:
    """Run one action inside the primary runtime container.

    Args:
        context (SimpleNamespace): Normalized runtime action context.
        action (str): Inner action to run inside the runtime container.

    Returns:
        Dict[str, object]: Inner runtime action payload.
    """
    return _docker_exec_autonomy_service(
        root=context.root,
        compose_file=context.compose_file,
        env_file=context.env_file,
        project_name=context.project_name,
        service_name=context.service_name,
        timeout_seconds=context.timeout_seconds,
        action=action,
        args=context.args,
    )


def _handle_start_action(context: SimpleNamespace) -> Dict[str, object]:
    """Handle the Docker runtime `start` action.

    Args:
        context (SimpleNamespace): Normalized runtime action context.

    Returns:
        Dict[str, object]: Start-action payload.
    """
    up = docker_runtime_services.docker_up_runtime(
        root=context.root,
        compose_file=context.compose_file,
        env_file=context.env_file,
        project_name=context.project_name,
        service_names=context.required_services,
        build=context.build,
        timeout_seconds=context.timeout_seconds,
    )
    if normalize_int(up.get('exit_code', 1), default=1) != 0:
        return up
    ready = docker_runtime_services.wait_for_required_services_ready(
        service_name=context.service_name,
        required_services=context.required_services,
        compose_file=context.compose_file,
        env_file=context.env_file,
        project_name=context.project_name,
        timeout_seconds=context.timeout_seconds,
        require_healthy=True,
    )
    if bool(ready.get('ready')):
        return {'exit_code': 0, 'issues': [], 'details': {'up': up, 'ready': ready}}
    return {
        'exit_code': 1,
        'issues': ['docker_start_required_services_not_ready'],
        'details': {'up': up, 'ready': ready},
    }


def _handle_stop_action(context: SimpleNamespace) -> Dict[str, object]:
    """Handle the Docker runtime `stop` action.

    Args:
        context (SimpleNamespace): Normalized runtime action context.

    Returns:
        Dict[str, object]: Stop-action payload.
    """
    return _run_docker_down(context=context)


def _handle_restart_action(context: SimpleNamespace) -> Dict[str, object]:
    """Handle the Docker runtime `restart` action.

    Args:
        context (SimpleNamespace): Normalized runtime action context.

    Returns:
        Dict[str, object]: Restart-action payload.
    """
    down = _run_docker_down(context=context)
    if normalize_int(down.get('exit_code', 1), default=1) != 0:
        return {
            'exit_code': 1,
            'issues': ['docker_down_failed_during_restart'],
            'details': {'down': down},
        }
    up = docker_runtime_services.docker_up_runtime(
        root=context.root,
        compose_file=context.compose_file,
        env_file=context.env_file,
        project_name=context.project_name,
        service_names=context.required_services,
        build=context.build,
        timeout_seconds=context.timeout_seconds,
    )
    if normalize_int(up.get('exit_code', 1), default=1) != 0:
        return up
    ready = docker_runtime_services.wait_for_required_services_ready(
        service_name=context.service_name,
        required_services=context.required_services,
        compose_file=context.compose_file,
        env_file=context.env_file,
        project_name=context.project_name,
        timeout_seconds=context.timeout_seconds,
        require_healthy=True,
    )
    if bool(ready.get('ready')):
        return {'exit_code': 0, 'issues': [], 'details': {'down': down, 'up': up, 'ready': ready}}
    return {
        'exit_code': 1,
        'issues': ['docker_restart_required_services_not_ready'],
        'details': {'down': down, 'up': up, 'ready': ready},
    }


def _status_exit_code(*, status: Dict[str, object], args: SimpleNamespace) -> int:
    """Return the status exit code for requested running and health checks.

    Args:
        status (Dict[str, object]): Current Docker runtime status payload.
        args (SimpleNamespace): Parsed CLI/runtime arguments.

    Returns:
        int: Exit code implied by requested status constraints.
    """
    code = 0
    if bool(args.require_running) and not bool(status.get('running')):
        code = 1
    if bool(args.require_healthy) and not bool(status.get('healthy')):
        code = max(code, 2)
    return code


def _handle_status_action(context: SimpleNamespace) -> Dict[str, object]:
    """Handle the Docker runtime `status` action.

    Args:
        context (SimpleNamespace): Normalized runtime action context.

    Returns:
        Dict[str, object]: Status-action payload.
    """
    status = docker_runtime_services.collect_docker_runtime_status(
        service_name=context.service_name,
        required_services=context.required_services,
        compose_file=context.compose_file,
        env_file=context.env_file,
        project_name=context.project_name,
        timeout_seconds=context.timeout_seconds,
    )
    code = _status_exit_code(status=status, args=context.args)
    return {
        'exit_code': code,
        'issues': [] if code == 0 else ['docker_status_requirements_failed'],
        'details': status,
    }


def _handle_reap_orphans_action(context: SimpleNamespace) -> Dict[str, object]:
    """Handle the Docker runtime `reap-orphans` action.

    Args:
        context (SimpleNamespace): Normalized runtime action context.

    Returns:
        Dict[str, object]: Orphan-reaping payload.
    """
    status = docker_runtime_services.collect_docker_runtime_status(
        service_name=context.service_name,
        required_services=context.required_services,
        compose_file=context.compose_file,
        env_file=context.env_file,
        project_name=context.project_name,
        timeout_seconds=context.timeout_seconds,
    )
    if not _docker_service_running(status, context.service_name):
        return {'exit_code': 0, 'issues': [], 'details': {'message': 'container_not_running'}}
    result = _run_inner_runtime_action(context=context, action='reap-orphans')
    if normalize_int(result.get('exit_code', 1), default=1) != 0:
        result = dict(result)
        result['issues'] = ['docker_reap_orphans_failed']
    return result


def _collect_doctor_issues(*, status: Dict[str, object], args: SimpleNamespace) -> List[str]:
    """Collect doctor issues implied by current Docker runtime status.

    Args:
        status (Dict[str, object]): Current Docker runtime status payload.
        args (SimpleNamespace): Parsed CLI/runtime arguments.

    Returns:
        List[str]: Doctor issues implied by the current runtime status.
    """
    issues: List[str] = []
    if bool(args.require_running) and not bool(status.get('all_required_running')):
        issues.append('docker_required_services_not_running')
    if bool(args.require_healthy) and not bool(status.get('all_required_healthy')):
        issues.append('docker_required_services_unhealthy')
    if bool(status.get('non_running_required_services')):
        issues.append('docker_required_services_not_running')
    if bool(status.get('unhealthy_required_services')):
        issues.append('docker_required_services_unhealthy')
    if bool(args.require_orphan_free) and bool(status.get('orphan_containers')):
        issues.append('docker_runtime_orphan_containers_detected')
    return issues


def _handle_doctor_action(context: SimpleNamespace) -> Dict[str, object]:
    """Handle the Docker runtime `doctor` action.

    Args:
        context (SimpleNamespace): Normalized runtime action context.

    Returns:
        Dict[str, object]: Doctor-action payload.
    """
    status = docker_runtime_services.collect_docker_runtime_status(
        service_name=context.service_name,
        required_services=context.required_services,
        compose_file=context.compose_file,
        env_file=context.env_file,
        project_name=context.project_name,
        timeout_seconds=context.timeout_seconds,
    )
    issues = _collect_doctor_issues(status=status, args=context.args)
    inner = {'exit_code': 0, 'stdout': '', 'stderr': ''}
    if _docker_service_running(status, context.service_name):
        inner = _run_inner_runtime_action(context=context, action='doctor')
        if normalize_int(inner.get('exit_code', 1), default=1) != 0:
            issues.append('docker_runtime_inner_doctor_failed')
    else:
        issues.append('docker_runtime_service_not_running')
    issues = dedupe_preserve_order(issues)
    return {
        'exit_code': 0 if not issues else 1,
        'issues': issues,
        'details': {'status': status, 'inner_doctor': inner},
    }


def _handle_recover_action(context: SimpleNamespace) -> Dict[str, object]:
    """Handle the Docker runtime `recover` action.

    Args:
        context (SimpleNamespace): Normalized runtime action context.

    Returns:
        Dict[str, object]: Recover-action payload.
    """
    down = _run_docker_down(context=context)
    if normalize_int(down.get('exit_code', 1), default=1) != 0:
        return {'exit_code': 1, 'issues': ['docker_recover_down_failed'], 'details': {'down': down}}
    up = docker_runtime_services.docker_up_runtime(
        root=context.root,
        compose_file=context.compose_file,
        env_file=context.env_file,
        project_name=context.project_name,
        service_names=context.required_services,
        build=context.build,
        timeout_seconds=context.timeout_seconds,
    )
    if normalize_int(up.get('exit_code', 1), default=1) != 0:
        return {'exit_code': 1, 'issues': ['docker_recover_up_failed'], 'details': {'up': up}}
    required_ready = docker_runtime_services.wait_for_required_services_ready(
        service_name=context.service_name,
        required_services=context.required_services,
        compose_file=context.compose_file,
        env_file=context.env_file,
        project_name=context.project_name,
        timeout_seconds=context.timeout_seconds,
        require_healthy=True,
    )
    if not bool(required_ready.get('ready')):
        return {
            'exit_code': 1,
            'issues': ['docker_recover_required_services_not_ready'],
            'details': {'down': down, 'up': up, 'required_ready': required_ready},
        }
    ready = docker_runtime_services.wait_for_runtime_exec_ready(
        service_name=context.service_name,
        compose_file=context.compose_file,
        env_file=context.env_file,
        project_name=context.project_name,
        timeout_seconds=context.timeout_seconds,
    )
    if not bool(ready.get('ready')):
        return {
            'exit_code': 1,
            'issues': ['docker_recover_runtime_exec_not_ready'],
            'details': {'down': down, 'up': up, 'ready': ready},
        }
    doctor = _run_inner_runtime_action(context=context, action='doctor')
    code = normalize_int(doctor.get('exit_code', 1), default=1)
    return {
        'exit_code': code,
        'issues': [] if code == 0 else ['docker_recover_doctor_failed'],
        'details': {
            'down': down,
            'up': up,
            'required_ready': required_ready,
            'ready': ready,
            'doctor': doctor,
        },
    }
