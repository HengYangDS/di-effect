"""Shared CI emulation readiness and docker-gate helpers.

Responsibility: probe local CI emulation readiness, sync missing hosted templates, and enforce Docker-gate policy for local invocations.
Usage: import from the CI emulation control runtime and focused package tests.
Boundary: readiness and gate helpers only; no lane orchestration.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import sys
from pathlib import Path
from typing import Dict

from di_effect_tooling.cli.reporting.output import emit_line
from di_effect_tooling.process.commands.discovery import find_executable
from di_effect_tooling.process.commands.discovery import resolve_npx_command
from di_effect_tooling.process.commands.execution.run import run_command
from di_effect_tooling.process.commands.results.access import command_detail
from di_effect_tooling.process.commands.results.access import command_exit_code
from di_effect_tooling.repo.ci.gitlab_validation import available_gitlab_validators
from di_effect_tooling.repo.ci.gitlab_validation import gitlab_ci_local_available
from di_effect_tooling.repo.env.hosted_ci import is_hosted_ci_environment
from di_effect_tooling.repo.hooks.settings.model import HOOKS_ENV
from di_effect_tooling.repo.hooks.settings.runtime import hook_runtime_uses_host
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_module_command,
)
from di_effect_tooling.repo.runtime.paths.pythonpath import apply_pythonpath
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_CI_GATE_SERVICE
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_PROJECT_NAME
from di_effect_tooling.repo.tool_stack.defaults import AUTONOMY_COMPOSE_REL

# ============================================================================
# Types and Constants
# ============================================================================

VALID_MODES = frozenset({'check', 'github', 'gitlab', 'both'})
DOCKER_GATE_MARKER_ENV = 'DI_EFFECT_IN_DOCKER_GATE'

# ============================================================================
# Public API
# ============================================================================


def collect_readiness(*, root: Path) -> Dict[str, object]:
    """Collect tool readiness for repo-local CI emulation lanes."""
    docker_available = bool(find_executable('docker'))
    docker_daemon_ready = False
    docker_error = ''
    if docker_available:
        docker_result = run_command(
            ['docker', 'info'],
            cwd=root,
            check=False,
            capture_output=True,
        )
        docker_daemon_ready = command_exit_code(docker_result) == 0
        if not docker_daemon_ready:
            docker_error = command_detail(docker_result)

    act_available = bool(find_executable('act'))
    gitlab_available = gitlab_ci_local_available(
        resolver=find_executable,
        npx_resolver=resolve_npx_command,
    )
    gitlab_validator_backends = list(
        available_gitlab_validators(
            resolver=find_executable,
            npx_resolver=resolve_npx_command,
        )
    )
    act_ready = bool(act_available and docker_available and docker_daemon_ready)
    gitlab_ready = bool(gitlab_available and docker_available and docker_daemon_ready)
    return {
        'docker_available': docker_available,
        'docker_daemon_ready': docker_daemon_ready,
        'docker_error': docker_error,
        'act_available': act_available,
        'gitlab_ci_local_available': gitlab_available,
        'gitlab_validator_available': bool(gitlab_validator_backends),
        'gitlab_validator_backends': gitlab_validator_backends,
        'act_ready': act_ready,
        'gitlab_ready': gitlab_ready,
        'both_ready': bool(act_ready and gitlab_ready),
    }


def emit_readiness(readiness: Dict[str, object]) -> None:
    """Emit one concise readiness summary."""
    raw_validator_backends = readiness.get('gitlab_validator_backends')
    if isinstance(raw_validator_backends, (list, tuple)):
        validator_backends = tuple(str(item) for item in raw_validator_backends)
    else:
        validator_backends = ()
    emit_line(
        (
            'CI emulators readiness: docker={}/{} act={} gitlab-ci-local={} '
            'gitlab-validator={} act_ready={} gitlab_ready={}'
        ).format(
            readiness.get('docker_available'),
            readiness.get('docker_daemon_ready'),
            readiness.get('act_available'),
            readiness.get('gitlab_ci_local_available'),
            ','.join(validator_backends) or 'none',
            readiness.get('act_ready'),
            readiness.get('gitlab_ready'),
        )
    )
    docker_error = str(readiness.get('docker_error') or '').strip()
    if docker_error:
        emit_line(f'Docker check error: {docker_error}')


def enforce_docker_gate_policy() -> None:
    """Enforce docker-gate execution for local developer invocations."""
    if hook_runtime_uses_host():
        return
    if os.environ.get(DOCKER_GATE_MARKER_ENV) == '1':
        return
    if is_hosted_ci_environment():
        return

    compose_hint = f'docker compose --project-name {AUTONOMY_COMPOSE_PROJECT_NAME} -f {AUTONOMY_COMPOSE_REL} up -d {AUTONOMY_CI_GATE_SERVICE}'
    exec_hint = (
        'docker compose --project-name '
        f'{AUTONOMY_COMPOSE_PROJECT_NAME} -f {AUTONOMY_COMPOSE_REL} exec -T {AUTONOMY_CI_GATE_SERVICE} di-effect ci emulation --mode check'
    )
    message = (
        'Local CI emulators must run inside Docker gate. '
        f'Start gate with: {compose_hint} ; then execute: {exec_hint} . '
        f"Break-glass: set {HOOKS_ENV}='runtime=host' for this invocation."
    )
    raise RuntimeError(message)


def sync_hosted_ci_templates(*, root: Path, target: str) -> bool:
    """Materialize hosted CI files from repository templates when missing."""
    command = build_required_command_plane_module_command(
        'di_effect_tooling.repo.ci.cli.templates',
        '--target',
        target,
        '--force',
        python_executable=sys.executable,
    )
    result = run_command(
        command,
        cwd=root,
        env=apply_pythonpath(root=root),
        check=False,
        capture_output=True,
    )
    if command_exit_code(result) == 0:
        emit_line(f'Synced hosted CI template for target={target}.')
        return True
    emit_line(f'Failed to sync hosted CI template for target={target}: {command_detail(result)}')
    return False
