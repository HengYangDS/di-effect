"""Integration stack runtime control.

Responsibility: execute evidence-backed integration stack actions after CLI parsing.
Usage: import `run(args)` from thin command-kernel wrappers.
Boundary: evidence lifecycle and compose action orchestration only; CLI declaration stays in wrappers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Sequence
from typing import Tuple

from di_effect_tooling.evidence.location import validate_evidence_options
from di_effect_tooling.evidence.session import EvidenceSession
from di_effect_tooling.evidence.session import finalize_evidence_run
from di_effect_tooling.repo.integration.runtime.context import COMPOSE_PARALLEL_LIMIT_AUTO
from di_effect_tooling.repo.integration.runtime.context import build_integration_runtime_context
from di_effect_tooling.repo.integration.runtime.context import record_missing_env_file_assumption
from di_effect_tooling.repo.integration.runtime.context import record_missing_profiles_assumption
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace
from di_effect_tooling.repo.tool_stack.compose.execution import build_compose_base_args
from di_effect_tooling.workflow.execution.support.evidence import make_evidence_execute
from di_effect_tooling.workflow.execution.support.steps import run_labeled_command

# ============================================================================
# Types and Constants
# ============================================================================

VALID_ACTIONS = ('up', 'down', 'ps', 'logs')
DEFAULTS = RuntimeNamespace(
    action=None,
    env_file=None,
    compose_file='tools/autonomy/docker-compose.integration.yml',
    profile='',
    parallel_limit=COMPOSE_PARALLEL_LIMIT_AUTO,
    tail='200',
    auto_down=False,
    evidence_dir=None,
    evidence_tag=None,
)

# ============================================================================
# Public API
# ============================================================================


def run(args: RuntimeNamespace) -> int:
    """Execute one integration stack action."""
    validate_action(str(args.action))
    validate_evidence_options(args.evidence_dir, args.evidence_tag)
    context = build_integration_runtime_context(
        args,
        set_python_no_bytecode=False,
    )
    evidence = EvidenceSession.from_args(
        root=context.root,
        args=args,
        log_name='integration-stack.log',
        metadata={
            'tool': 'run_integration_stack',
            'action': args.action,
            'compose_file': str(context.compose_file),
            'profile': args.profile,
            'auto_down': args.auto_down,
        },
    )
    evidence.emit(f'compose_file={context.compose_file}')
    if context.resolved_env_file:
        evidence.emit(f'env_file={context.resolved_env_file}')
    else:
        record_missing_env_file_assumption(evidence)
    if context.profiles:
        evidence.emit(f'profiles={",".join(context.profiles)}')
    else:
        record_missing_profiles_assumption(evidence)

    base_args = build_compose_base_args(context.compose_file, context.profiles)
    execute = make_evidence_execute(evidence)
    exit_code = run_labeled_command(
        *_action_step(
            str(args.action),
            base_args=base_args,
            tail=str(args.tail),
        ),
        cwd=context.root,
        env=context.env,
        emit=evidence.emit,
        execute=execute,
        emit_failure=False,
    )
    if bool(args.auto_down) and str(args.action) != 'down':
        evidence.emit('Auto-down enabled; tearing down stack.')
        down_code = run_labeled_command(
            'Auto-down integration stack',
            [*base_args, 'down', '--remove-orphans'],
            cwd=context.root,
            env=context.env,
            emit=evidence.emit,
            execute=execute,
            emit_failure=False,
        )
        if exit_code == 0 and down_code != 0:
            exit_code = down_code
    finalize_evidence_run(
        evidence,
        'integration_stack',
        exit_code=exit_code,
        extra={'action': args.action},
    )
    return exit_code


def validate_action(action: str) -> None:
    """Validate one supported integration-stack action."""
    if action not in VALID_ACTIONS:
        raise ValueError('action must be one of: up, down, ps, logs')


# ============================================================================
# Private Helpers
# ============================================================================


def _action_step(
    action: str,
    *,
    base_args: Sequence[str],
    tail: str,
) -> Tuple[str, List[str]]:
    if action == 'up':
        return 'Starting integration stack', [*base_args, 'up', '-d']
    if action == 'down':
        return 'Stopping integration stack', [*base_args, 'down', '--remove-orphans']
    if action == 'ps':
        return 'Listing integration stack status', [*base_args, 'ps']
    return 'Reading integration stack logs', [*base_args, 'logs', '--tail', str(tail)]
