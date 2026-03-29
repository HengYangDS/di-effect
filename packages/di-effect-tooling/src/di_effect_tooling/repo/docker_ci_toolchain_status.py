"""Canonical Docker CI-toolchain readiness probe helpers.

Responsibility: Build and normalize Docker gate readiness probes for CI emulation.
Usage: Import from runtime-management scripts that need dockerized toolchain status.
Boundary: Assemble probe commands and parse payloads; caller owns command execution adapters.
"""

# ============================================================================
# Imports
# ============================================================================

import json
from pathlib import Path
from typing import Callable
from typing import Dict
from typing import List
from typing import Optional

from di_effect_tooling.repo.external_quality_tool_catalog import external_quality_tool_names
from di_effect_tooling.repo.gitlab_ci_validation_runtime import GITLAB_VALIDATOR_TOOL_NAMES

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'collect_docker_ci_toolchain_status',
]

# ============================================================================
# Public API
# ============================================================================


def collect_docker_ci_toolchain_status(  # noqa: PLR0913
    *,
    root: Path,
    runtime_selected: str,
    docker_status: Dict[str, object],
    compose_file: Path,
    env_file: Optional[Path],
    project_name: str,
    service_name: str,
    timeout_seconds: int,
    compose_base_args: Callable[..., List[str]],
    safe_run_command: Callable[..., Dict[str, object]],
    not_checked: Callable[..., Dict[str, object]],
    dedupe_order: Callable[[List[str]], List[str]],
) -> Dict[str, object]:
    """Collect Docker CI-emulation readiness using the canonical external-tool catalog.

    Args:
        root (Path): Repository root used as the command working directory.
        runtime_selected (str): Selected runtime mode for the current execution path.
        docker_status (Dict[str, object]): Docker runtime availability payload.
        compose_file (Path): Compose file used to build docker compose commands.
        env_file (Optional[Path]): Optional compose env-file path.
        project_name (str): Docker compose project name.
        service_name (str): Runtime container service name.
        timeout_seconds (int): Timeout applied to the docker compose exec probe.
        compose_base_args (Callable[..., List[str]]): Factory for base docker compose args.
        safe_run_command (Callable[..., Dict[str, object]]): Command runner for probe execution.
        not_checked (Callable[..., Dict[str, object]]): Builder for canonical skipped payloads.
        dedupe_order (Callable[[List[str]], List[str]]): Stable de-duplication helper.

    Returns:
        Dict[str, object]: Normalized Docker CI-toolchain readiness payload.
    """
    if runtime_selected != 'docker':
        return not_checked(reason='runtime_not_docker')
    runtime_service = {}
    service_statuses = docker_status.get('service_statuses')
    if isinstance(service_statuses, dict):
        runtime_service = service_statuses.get(service_name) or {}
    runtime_running = bool(runtime_service.get('running')) or bool(docker_status.get('running'))
    if not runtime_running:
        return not_checked(reason='runtime_container_not_running')

    base_tools = [
        'act',
        'docker',
        'just',
        'node',
        'npm',
        'npx',
        'gitlab-ci-local',
        'glci',
        'yq',
        'fd',
        'mypy',
        'ty',
    ]
    external_tools = list(external_quality_tool_names())
    gitlab_validator_tools = list(GITLAB_VALIDATOR_TOOL_NAMES)
    probe_tools = dedupe_order(base_tools + external_tools + gitlab_validator_tools)
    probe_code = ''.join(
        [
            'import json, os, shutil;',
            'tools={0};'.format(json.dumps(probe_tools, ensure_ascii=True)),
            'external_quality_tools={0};'.format(json.dumps(external_tools, ensure_ascii=True)),
            'availability={name: bool(shutil.which(name)) for name in tools};',
            "sock='/var/run/docker.sock';",
            'socket_exists=os.path.exists(sock);',
            'socket_rw=os.access(sock, os.R_OK | os.W_OK);',
            "gitlab_available=availability.get('gitlab-ci-local') or availability.get('glci') or availability.get('npx');",
            "data={'checked': True, 'availability': availability, 'docker_socket_path': sock, 'docker_socket_exists': socket_exists, 'docker_socket_rw': socket_rw, 'gitlab_ci_local_available': bool(gitlab_available)};",
            "data['act_ready']=bool(availability.get('act') and availability.get('docker') and socket_rw);",
            "data['gitlab_ready']=bool(data['gitlab_ci_local_available'] and availability.get('docker') and socket_rw);",
            "data['type_gates_ready']=bool(availability.get('mypy') and availability.get('ty'));",
            "data['external_quality_tools']=external_quality_tools;",
            "data['external_quality_tools_ready']=bool(all(availability.get(name) for name in external_quality_tools));",
            "data['ci_emulation_ready']=bool(data['act_ready'] and data['gitlab_ready']);",
            'print(json.dumps(data, ensure_ascii=True))',
        ]
    )
    command = [
        *compose_base_args(
            compose_file=compose_file,
            env_file=env_file,
            project_name=project_name,
        ),
        'exec',
        '-T',
        service_name,
        'python',
        '-c',
        probe_code,
    ]
    result = safe_run_command(command, cwd=root, timeout_seconds=timeout_seconds)
    if _coerce_int(result.get('returncode', 1), default=1) != 0:
        return not_checked(
            reason='docker_compose_exec_failed',
            extras={
                'command': command,
                'stderr': result.get('stderr', ''),
                'stdout': result.get('stdout', ''),
            },
        )
    raw = str(result.get('stdout') or '').strip()
    if not raw:
        return not_checked(reason='empty_probe_output', extras={'command': command})
    try:
        payload = json.loads(raw.splitlines()[-1])
    except ValueError:
        return not_checked(
            reason='invalid_probe_json',
            extras={'command': command, 'stdout': raw},
        )
    if not isinstance(payload, dict):
        return not_checked(reason='invalid_probe_payload', extras={'command': command})
    availability = payload.get('availability')
    if not isinstance(availability, dict):
        availability = {}
    payload['gitlab_validator_backends'] = [
        name for name in GITLAB_VALIDATOR_TOOL_NAMES if bool(availability.get(name))
    ]
    payload['gitlab_validator_available'] = bool(payload['gitlab_validator_backends'])
    payload['command'] = command
    return payload


# ============================================================================
# Private Helpers
# ============================================================================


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
