"""Task-add command helpers.

Responsibility: own task-add context loading, payload normalization, validation, and event assembly.
Usage: imported by `tasks.py` so the public task-add entrypoint stays concise.
Boundary: Owns the dependency-injected task-add runner and its private support helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Optional
from typing import Tuple

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def run_task_add_with_deps(args: RuntimeNamespace, *, deps: DynamicValue) -> int:
    """Execute the task-add command flow."""
    context, exit_code = _task_add_context(args, deps=deps)
    if exit_code is not None or context is None:
        return int(exit_code or 1)
    payload, exit_code = _task_add_payload(args, deps=deps)
    if exit_code is not None or payload is None:
        return int(exit_code or 1)
    if args.files_from_git:
        payload.files = deps.merge_files(
            payload.files, deps.git_status_files(cwd=context.paths.root)
        )
    validation_error = _task_add_validation_error(
        args, payload=payload, tasks=context.tasks, deps=deps
    )
    if validation_error:
        return deps.fail(validation_error)
    payload.kernel_metadata = deps.directive_adjusted_kernel_metadata(
        {
            'files': payload.files,
            'shared_files': payload.shared_files,
            'context_refs': payload.context_refs,
            **payload.kernel_metadata,
        },
        payload.kernel_metadata,
        deps.sync_active_directive(paths=context.paths),
    )
    snapshot = deps.resolve_control_plane_snapshot(paths=context.paths)
    observation_error = deps.task_mutation_observation_error(
        snapshot,
        agent_id=context.agent_id,
        task_id='',
        action_label=f'task creation for {args.task_id}',
        coordination_task_ids=payload.depends_on_task_ids,
        extra_context_refs=payload.context_refs,
        force=False,
        force_available=False,
    )
    if observation_error:
        return deps.fail(observation_error)
    deps.append_event(
        _task_add_event(args, agent_id=context.agent_id, payload=payload),
        paths=context.paths,
    )
    deps.finalize_task_mutation(
        agent_id=context.agent_id,
        paths=context.paths,
        coordination_task_ids=deps.merged_task_scope([args.task_id], payload.depends_on_task_ids),
        extra_context_refs=payload.context_refs,
    )
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _task_add_context(
    args: RuntimeNamespace,
    *,
    deps: DynamicValue,
) -> Tuple[Optional[RuntimeNamespace], Optional[int]]:
    """Return task-add context after duplicate-task guards pass."""
    context, exit_code = deps.task_command_context(args)
    if exit_code is not None or context is None:
        return None, exit_code
    tasks, _ = deps.build_state(deps.load_events(paths=context.paths))
    if args.task_id in tasks:
        return None, deps.fail('Task already exists. Use task update instead.')
    context.tasks = tasks
    return context, None


def _task_add_payload(
    args: RuntimeNamespace,
    *,
    deps: DynamicValue,
) -> Tuple[Optional[RuntimeNamespace], Optional[int]]:
    """Normalize task-add inputs into one mutation payload."""
    try:
        depends_on_task_ids = deps.normalize_task_ids(
            getattr(args, 'depends_on', None), strict=True
        )
    except ValueError as exc:
        return None, deps.fail(f'Invalid depends-on task id. {exc}')
    try:
        task_branch = deps.normalize_task_branch_value(
            args.task_id, getattr(args, 'task_branch', None)
        )
    except ValueError as exc:
        return None, deps.fail(str(exc))
    try:
        risk_budget = deps.risk_budget_option(getattr(args, 'risk_budget', None))
    except deps.typer.BadParameter as exc:
        return None, deps.fail(str(exc))
    return (
        RuntimeNamespace(
            files=deps.normalize_files(args.files),
            depends_on_task_ids=depends_on_task_ids,
            context_refs=deps.normalize_context_refs(getattr(args, 'context_ref', None)),
            shared_files=deps.normalize_files(getattr(args, 'shared_files', '')),
            shared_file_owner_task_id=str(
                getattr(args, 'shared_file_owner_task_id', '') or ''
            ).strip(),
            commit_cadence_minutes=int(getattr(args, 'commit_cadence_minutes', 0) or 0),
            commit_type=str(getattr(args, 'commit_type', '') or ''),
            kernel_metadata=deps.task_kernel_metadata(args),
            transition_rows=deps.task_transition_contracts(args),
            task_branch=task_branch,
            goal=str(getattr(args, 'goal', '') or '').strip(),
            reason=str(getattr(args, 'reason', '') or '').strip(),
            acceptance=deps.parse_task_acceptance_input(getattr(args, 'acceptance', None)),
            responsible_agent_id=deps.args_responsible_agent_id(args),
            risk_budget=risk_budget,
        ),
        None,
    )


def _task_add_validation_error(
    args: RuntimeNamespace,
    *,
    payload: RuntimeNamespace,
    tasks: object,
    deps: DynamicValue,
) -> str:
    """Return the first task-add validation error, if any."""
    for error in (
        deps.task_contract_error(
            goal=payload.goal,
            acceptance=payload.acceptance,
            risk_budget=payload.risk_budget,
            responsible_agent_id=payload.responsible_agent_id,
        ),
        deps.blocked_status_reason_error(status=args.status, reason=payload.reason),
        deps.dependency_reference_error(
            task_id=args.task_id,
            depends_on_task_ids=payload.depends_on_task_ids,
            tasks=tasks,
        ),
        deps.shared_coordination_error(
            files=payload.files,
            shared_files=payload.shared_files,
            shared_file_owner_task_id=payload.shared_file_owner_task_id,
        ),
    ):
        if error:
            return error
    return ''


def _task_add_event(
    args: RuntimeNamespace,
    *,
    agent_id: str,
    payload: RuntimeNamespace,
) -> dict:
    """Build the task-add event payload from normalized inputs."""
    event = {
        'type': 'task.add',
        'agent': agent_id,
        'task_id': args.task_id,
        'title': args.title,
        'status': args.status,
        'scope': args.scope,
        'priority': args.priority,
        'files': payload.files,
        'task_branch': payload.task_branch,
        'goal': payload.goal,
        'acceptance': payload.acceptance,
        'risk_budget': payload.risk_budget,
        'responsible_agent_id': payload.responsible_agent_id,
    }
    optional_fields = (
        ('depends_on_task_ids', payload.depends_on_task_ids),
        ('context_refs', payload.context_refs),
        ('reason', payload.reason),
        ('commit_type', payload.commit_type),
        ('shared_files', payload.shared_files),
        ('shared_file_owner_task_id', payload.shared_file_owner_task_id),
        ('commit_cadence_minutes', payload.commit_cadence_minutes),
    )
    for key, value in optional_fields:
        if value:
            event[key] = value
    event.update(payload.kernel_metadata)
    if payload.transition_rows:
        event['transitions'] = payload.transition_rows
    return event
