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

import di_effect_compat.runtime.attrs as attrs
from di_effect_core.normalize.numbers import normalize_int
from di_effect_tooling.repo.ci.catalog import external_quality_tool_names
from di_effect_tooling.repo.ci.gitlab_validation import GITLAB_VALIDATOR_TOOL_NAMES
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Public API
# ============================================================================


@attrs.define(frozen=True, slots=False)
class DockerCiToolchainProbeContext:
    """Execution context for one Docker CI-toolchain readiness probe."""

    root: Path
    compose_file: Path
    env_file: Optional[Path]
    project_name: str
    service_name: str
    timeout_seconds: int
    compose_base_args: Callable[..., List[str]]
    safe_run_command: Callable[..., Dict[str, object]]
    not_checked: Callable[..., Dict[str, object]]
    dedupe_order: Callable[[List[str]], List[str]]


def collect_docker_ci_toolchain_status(
    *,
    runtime_selected: str,
    docker_status: Dict[str, object],
    context: DockerCiToolchainProbeContext,
) -> Dict[str, object]:
    """Collect Docker CI-emulation readiness using the canonical external-tool catalog."""
    if runtime_selected != 'docker':
        return context.not_checked(reason='runtime_not_docker')
    service_statuses = mapping_or_empty(docker_status.get('service_statuses'))
    runtime_service = mapping_or_empty(service_statuses.get(context.service_name))
    runtime_running = bool(runtime_service.get('running')) or bool(docker_status.get('running'))
    if not runtime_running:
        return context.not_checked(reason='runtime_container_not_running')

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
    probe_tools = context.dedupe_order(base_tools + external_tools + gitlab_validator_tools)
    probe_code = ''.join(
        [
            'import json, os, shutil;',
            f'tools={json.dumps(probe_tools, ensure_ascii=True)};',
            f'external_quality_tools={json.dumps(external_tools, ensure_ascii=True)};',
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
        *context.compose_base_args(
            compose_file=context.compose_file,
            env_file=context.env_file,
            project_name=context.project_name,
        ),
        'exec',
        '-T',
        context.service_name,
        'python',
        '-c',
        probe_code,
    ]
    result = context.safe_run_command(
        command,
        cwd=context.root,
        timeout_seconds=context.timeout_seconds,
    )
    if normalize_int(result.get('exit_code', 1), default=1) != 0:
        return context.not_checked(
            reason='docker_compose_exec_failed',
            extras={
                'command': command,
                'exit_code': normalize_int(result.get('exit_code', 1), default=1),
                'ok': bool(result.get('ok', False)),
                'stderr': result.get('stderr', ''),
                'stdout': result.get('stdout', ''),
            },
        )
    raw = str(result.get('stdout') or '').strip()
    if not raw:
        return context.not_checked(reason='empty_probe_output', extras={'command': command})
    try:
        payload = json.loads(raw.splitlines()[-1])
    except ValueError:
        return context.not_checked(
            reason='invalid_probe_json',
            extras={'command': command, 'stdout': raw},
        )
    if not isinstance(payload, dict):
        return context.not_checked(reason='invalid_probe_payload', extras={'command': command})
    payload = mapping_or_empty(payload)
    availability = mapping_or_empty(payload.get('availability'))
    payload['gitlab_validator_backends'] = [
        name for name in GITLAB_VALIDATOR_TOOL_NAMES if bool(availability.get(name))
    ]
    payload['gitlab_validator_available'] = bool(payload['gitlab_validator_backends'])
    payload['command'] = command
    return payload
