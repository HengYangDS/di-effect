"""Integration suite runtime control.

Responsibility: execute evidence-backed integration stack bring-up and connector tests after CLI parsing.
Usage: import `run(args)` from thin command-kernel wrappers.
Boundary: evidence lifecycle and suite orchestration only; CLI declaration stays in wrappers.
"""

# ============================================================================
# Imports
# ============================================================================

import sys
from typing import List
from typing import Sequence

from di_effect_tooling.evidence.assumptions import record_assumption
from di_effect_tooling.evidence.location import validate_evidence_options
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import finalize_evidence_run
from di_effect_tooling.repo.autonomy.runtime.docker.services import wait_for_required_services_ready
from di_effect_tooling.repo.integration.runtime.context import COMPOSE_PARALLEL_LIMIT_AUTO
from di_effect_tooling.repo.integration.runtime.context import build_integration_runtime_context
from di_effect_tooling.repo.integration.runtime.context import record_missing_env_file_assumption
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_required_command_plane_tool_command,
)
from di_effect_tooling.repo.tool_stack.compose.execution import build_compose_base_args
from di_effect_tooling.tests.run_args import append_run_tests_args
from di_effect_tooling.workflow.execution.support.evidence import make_evidence_execute
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_PYTEST_ARGS = (
    '-n',
    '0',
    'tests/integration/test_connectors_integration.py',
)
DEFAULTS = RuntimeNamespace(
    env_file=None,
    compose_file='tools/autonomy/docker-compose.integration.yml',
    profile='heavy',
    parallel_limit=COMPOSE_PARALLEL_LIMIT_AUTO,
    no_docker=False,
    wait_timeout=120,
    pytest_args=None,
    evidence_dir=None,
    evidence_tag=None,
)

# ============================================================================
# Public API
# ============================================================================


def run(args: RuntimeNamespace) -> int:
    """Execute the integration-suite workflow."""
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    context = build_integration_runtime_context(
        args,
        set_python_no_bytecode=True,
    )
    evidence = EvidenceSession.from_args(
        root=context.root,
        args=args,
        log_name='integration-suite.log',
        metadata={'tool': 'run_integration_suite'},
    )
    if context.resolved_env_file:
        evidence.emit(f'env_file={context.resolved_env_file}')
    else:
        record_missing_env_file_assumption(evidence)

    execute = make_evidence_execute(evidence)
    exit_code = 0
    if not bool(args.no_docker):
        exit_code = run_labeled_command(
            'Starting integration stack',
            [*build_compose_base_args(context.compose_file, context.profiles), 'up', '-d'],
            cwd=context.root,
            env=context.env,
            emit=evidence.emit,
            execute=execute,
            emit_failure=False,
        )
        if exit_code != 0:
            finalize_evidence_run(
                evidence,
                'integration_suite',
                exit_code=exit_code,
            )
            return exit_code
        services = _service_names(context.profiles)
        readiness = wait_for_required_services_ready(
            service_name=services[0],
            required_services=services,
            compose_file=context.compose_file,
            env_file=context.resolved_env_file,
            project_name=context.project_name,
            timeout_seconds=int(args.wait_timeout),
            require_healthy=True,
        )
        if not bool(readiness.get('ready')):
            finalize_evidence_run(
                evidence,
                'integration_suite',
                exit_code=1,
            )
            return 1

    pytest_args = _resolve_pytest_args(args, evidence)
    exit_code = run_labeled_command(
        'Running integration tests',
        _build_tests_command(
            pytest_args,
            tests_evidence_dir=evidence.evidence_dir / 'tests' if evidence.evidence_dir else None,
        ),
        cwd=context.root,
        env=context.env,
        emit=evidence.emit,
        execute=execute,
        emit_failure=False,
    )
    finalize_evidence_run(
        evidence,
        'integration_suite',
        exit_code=exit_code,
    )
    return exit_code


# ============================================================================
# Private Helpers
# ============================================================================


def _service_names(profiles: Sequence[str]) -> List[str]:
    services = ['postgres', 'mysql', 'redis', 'rabbitmq', 'kafka']
    if 'heavy' in profiles:
        services.extend(['mssql', 'dolphindb'])
    return services


def _resolve_pytest_args(args: RuntimeNamespace, evidence: EvidenceSession) -> List[str]:
    pytest_args = list(args.pytest_args or [])
    if pytest_args:
        return pytest_args
    record_assumption(
        evidence.evidence_dir,
        context='pytest args not provided',
        decision='use default connector integration test selection',
        alternatives=['explicit --pytest-args'],
        reason='provide a stable default test target',
    )
    return list(DEFAULT_PYTEST_ARGS)


def _build_tests_command(
    pytest_args: Sequence[str],
    *,
    tests_evidence_dir: object,
) -> List[str]:
    command = build_required_command_plane_tool_command(
        'test.run',
        python_executable=sys.executable,
    )
    append_run_tests_args(
        command,
        RuntimeNamespace(),
        overrides={
            'skip_registry_sync': True,
            'no_coverage': True,
        },
        pytest_args=pytest_args,
    )
    if tests_evidence_dir:
        command.extend(['--evidence-dir', str(tests_evidence_dir)])
    return command
