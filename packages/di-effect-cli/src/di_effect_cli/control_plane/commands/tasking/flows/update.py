"""Task-update command helpers.

Responsibility: own task-update context loading, payload normalization, validation, and event assembly.
Usage: imported by `tasks.py` so the public task-update entrypoint stays concise.
Boundary: Owns the dependency-injected task-update runner and its private support helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional
from typing import Tuple

from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def run_task_update_with_deps(args: RuntimeNamespace, *, deps: DynamicValue) -> int:
    """Execute the task-update command flow."""
    context, exit_code = _task_update_context(args, deps=deps)
    if exit_code is not None or context is None:
        return int(exit_code or 1)
    flags = _task_update_flags(args, deps=deps)
    payload, exit_code = _task_update_payload(
        args,
        current_task=context.current_task,
        flags=flags,
        paths=context.paths,
        deps=deps,
    )
    if exit_code is not None or payload is None:
        return int(exit_code or 1)
    validation_error = _task_update_validation_error(
        args,
        current_tasks=context.current_tasks,
        flags=flags,
        payload=payload,
        deps=deps,
    )
    if validation_error:
        return deps.fail(validation_error)
    payload.kernel_metadata = deps.directive_adjusted_kernel_metadata(
        {
            **context.current_task,
            'files': payload.combined_files,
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
        task_id=args.task_id,
        action_label=f'task update for {args.task_id}',
        extra_context_refs=payload.context_refs,
        force=False,
        force_available=False,
    )
    if observation_error:
        return deps.fail(observation_error)
    deps.append_event(
        _task_update_event(
            args,
            agent_id=context.agent_id,
            flags=flags,
            payload=payload,
        ),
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


def _task_update_context(
    args: RuntimeNamespace,
    *,
    deps: DynamicValue,
) -> Tuple[Optional[RuntimeNamespace], Optional[int]]:
    """Return task-update context after task existence checks pass."""
    context, exit_code = deps.task_command_context(args)
    if exit_code is not None or context is None:
        return None, exit_code
    current_tasks, _ = deps.build_state(deps.load_events(paths=context.paths))
    current_task = current_tasks.get(args.task_id) or {}
    if not current_task and not deps.task_exists(args.task_id):
        return None, deps.fail('Task not found. Use task add first.')
    context.current_tasks = current_tasks
    context.current_task = current_task
    return context, None


def _task_update_flags(args: RuntimeNamespace, *, deps: DynamicValue) -> RuntimeNamespace:
    """Return boolean update-presence flags for optional task-update fields."""
    return RuntimeNamespace(
        commit_type_provided=getattr(args, 'commit_type', None) is not None,
        task_branch_provided=getattr(args, 'task_branch', None) is not None,
        goal_provided=getattr(args, 'goal', None) is not None,
        acceptance_provided=getattr(args, 'acceptance', None) is not None,
        risk_budget_provided=getattr(args, 'risk_budget', None) is not None,
        responsible_agent_id_provided=deps.responsible_agent_id_option_provided(args),
        depends_on_provided=getattr(args, 'depends_on', None) is not None,
        context_refs_provided=getattr(args, 'context_ref', None) is not None,
        shared_files_provided=getattr(args, 'shared_files', None) is not None,
        shared_file_owner_task_id_provided=(
            getattr(args, 'shared_file_owner_task_id', None) is not None
        ),
        commit_cadence_minutes_provided=(getattr(args, 'commit_cadence_minutes', None) is not None),
        transitions_provided=getattr(args, 'transitions', None) is not None,
    )


def _collect_task_update_files(
    args: RuntimeNamespace,
    *,
    root: object,
    deps: DynamicValue,
) -> RuntimeNamespace:
    """Collect update-time file mutations from explicit files and git status."""
    files: List[str] = []
    files_changed = False
    if args.files_from_git:
        files = deps.merge_files(files, deps.git_status_files(cwd=root))
        files_changed = True
    if args.files:
        files = deps.merge_files(files, deps.normalize_files(args.files))
        files_changed = True
    return RuntimeNamespace(files=files, files_changed=files_changed)


def _task_update_payload(
    args: RuntimeNamespace,
    *,
    current_task: dict,
    flags: RuntimeNamespace,
    paths: RuntimeNamespace,
    deps: DynamicValue,
) -> Tuple[Optional[RuntimeNamespace], Optional[int]]:
    """Normalize task-update inputs into one mutation payload."""
    kernel_metadata = deps.task_kernel_metadata(args)
    try:
        depends_on_task_ids = (
            deps.normalize_task_ids(getattr(args, 'depends_on', None), strict=True)
            if flags.depends_on_provided
            else list(current_task.get('depends_on_task_ids') or [])
        )
    except ValueError as exc:
        return None, deps.fail(f'Invalid depends-on task id. {exc}')
    try:
        task_branch = (
            deps.normalize_task_branch_value(args.task_id, getattr(args, 'task_branch', None))
            if flags.task_branch_provided
            else str(current_task.get('task_branch') or '').strip()
        )
    except ValueError as exc:
        return None, deps.fail(str(exc))
    try:
        risk_budget = deps.risk_budget_option(getattr(args, 'risk_budget', None))
    except deps.typer.BadParameter as exc:
        return None, deps.fail(str(exc))
    file_state = _collect_task_update_files(args, root=paths.root, deps=deps)
    return (
        RuntimeNamespace(
            goal=str(getattr(args, 'goal', '') or '').strip() if flags.goal_provided else '',
            acceptance=(
                deps.parse_task_acceptance_input(getattr(args, 'acceptance', None))
                if flags.acceptance_provided
                else []
            ),
            responsible_agent_id=(
                deps.args_responsible_agent_id(args)
                if flags.responsible_agent_id_provided
                else deps.task_responsible_agent_id(current_task)
            ),
            depends_on_task_ids=depends_on_task_ids,
            context_refs=(
                deps.normalize_context_refs(getattr(args, 'context_ref', None))
                if flags.context_refs_provided
                else list(current_task.get('context_refs') or [])
            ),
            shared_files=(
                deps.normalize_files(getattr(args, 'shared_files', None))
                if flags.shared_files_provided
                else list(current_task.get('shared_files') or [])
            ),
            shared_file_owner_task_id=(
                str(getattr(args, 'shared_file_owner_task_id', '') or '').strip()
                if flags.shared_file_owner_task_id_provided
                else str(current_task.get('shared_file_owner_task_id') or '').strip()
            ),
            commit_cadence_minutes=(
                int(getattr(args, 'commit_cadence_minutes', 0) or 0)
                if flags.commit_cadence_minutes_provided
                else int(current_task.get('commit_cadence_minutes') or 0)
            ),
            task_branch=task_branch,
            risk_budget=risk_budget,
            files=file_state.files,
            files_changed=file_state.files_changed,
            combined_files=(
                file_state.files
                if file_state.files_changed
                else list(current_task.get('files') or [])
            ),
            kernel_metadata=kernel_metadata,
            kernel_metadata_provided=bool(kernel_metadata),
            transition_rows=deps.task_transition_contracts(args),
        ),
        None,
    )


def _task_update_missing_update_error(
    args: RuntimeNamespace,
    *,
    flags: RuntimeNamespace,
    payload: RuntimeNamespace,
) -> str:
    """Return the no-op update error when no mutable fields were provided."""
    updates = [
        bool(args.title),
        bool(args.scope),
        flags.task_branch_provided,
        flags.goal_provided,
        flags.acceptance_provided,
        flags.risk_budget_provided,
        flags.responsible_agent_id_provided,
        flags.depends_on_provided,
        flags.context_refs_provided,
        flags.shared_files_provided,
        flags.shared_file_owner_task_id_provided,
        flags.commit_cadence_minutes_provided,
        payload.files_changed,
        args.priority is not None,
        flags.commit_type_provided,
        payload.kernel_metadata_provided,
        flags.transitions_provided,
    ]
    if any(updates):
        return ''
    return (
        'No updates provided. Use --title, --scope, --task-branch, --goal, --acceptance, '
        '--risk-budget, --responsible-agent-id, --depends-on, --context-ref, --type, '
        '--files, --shared-files, --shared-file-owner-task-id, --transitions, or '
        '--commit-cadence-minutes.'
    )


def _task_update_field_error(
    args: RuntimeNamespace,
    *,
    flags: RuntimeNamespace,
    payload: RuntimeNamespace,
) -> str:
    """Return the first update-field validation error, if any."""
    checks = (
        (flags.goal_provided and not payload.goal, 'Goal cannot be empty when --goal is provided.'),
        (
            flags.acceptance_provided and not payload.acceptance,
            'Acceptance cannot be empty when --acceptance is provided.',
        ),
        (
            flags.risk_budget_provided and not payload.risk_budget,
            'Risk budget cannot be empty when --risk-budget is provided.',
        ),
        (
            flags.task_branch_provided and not payload.task_branch,
            'Task branch cannot be empty when --task-branch is provided.',
        ),
        (
            flags.responsible_agent_id_provided and not payload.responsible_agent_id,
            'Responsible agent id cannot be empty when --responsible-agent-id is provided.',
        ),
        (
            flags.depends_on_provided
            and getattr(args, 'depends_on', None) is not None
            and not payload.depends_on_task_ids,
            'Depends-on list cannot be empty when --depends-on is provided.',
        ),
        (
            flags.context_refs_provided
            and getattr(args, 'context_ref', None) is not None
            and not payload.context_refs,
            'Context-ref list cannot be empty when --context-ref is provided.',
        ),
        (
            flags.shared_files_provided and not payload.shared_files,
            'Shared files cannot be empty when --shared-files is provided.',
        ),
        (
            flags.shared_file_owner_task_id_provided and not payload.shared_file_owner_task_id,
            'Shared-file owner task id cannot be empty when --shared-file-owner-task-id is provided.',
        ),
    )
    for condition, message in checks:
        if condition:
            return message
    return ''


def _task_update_validation_error(
    args: RuntimeNamespace,
    *,
    current_tasks: object,
    flags: RuntimeNamespace,
    payload: RuntimeNamespace,
    deps: DynamicValue,
) -> str:
    """Return the first task-update validation error, if any."""
    for error in (
        _task_update_missing_update_error(args, flags=flags, payload=payload),
        _task_update_field_error(args, flags=flags, payload=payload),
        deps.dependency_reference_error(
            task_id=args.task_id,
            depends_on_task_ids=payload.depends_on_task_ids,
            tasks=current_tasks,
        ),
        deps.shared_coordination_error(
            files=payload.combined_files,
            shared_files=payload.shared_files,
            shared_file_owner_task_id=payload.shared_file_owner_task_id,
        ),
    ):
        if error:
            return error
    return ''


def _task_update_event(
    args: RuntimeNamespace,
    *,
    agent_id: str,
    flags: RuntimeNamespace,
    payload: RuntimeNamespace,
) -> dict:
    """Build the task-update event payload from normalized inputs."""
    event = {
        'type': 'task.update',
        'agent': agent_id,
        'task_id': args.task_id,
    }
    optional_fields = (
        (bool(args.title), 'title', args.title),
        (args.scope is not None, 'scope', args.scope),
        (flags.task_branch_provided, 'task_branch', payload.task_branch),
        (flags.goal_provided, 'goal', payload.goal),
        (flags.acceptance_provided, 'acceptance', payload.acceptance),
        (flags.risk_budget_provided, 'risk_budget', payload.risk_budget),
        (
            flags.responsible_agent_id_provided,
            'responsible_agent_id',
            payload.responsible_agent_id,
        ),
        (flags.depends_on_provided, 'depends_on_task_ids', payload.depends_on_task_ids),
        (flags.context_refs_provided, 'context_refs', payload.context_refs),
        (flags.shared_files_provided, 'shared_files', payload.shared_files),
        (
            flags.shared_file_owner_task_id_provided,
            'shared_file_owner_task_id',
            payload.shared_file_owner_task_id,
        ),
        (
            flags.commit_cadence_minutes_provided,
            'commit_cadence_minutes',
            payload.commit_cadence_minutes,
        ),
        (args.priority is not None, 'priority', args.priority),
        (
            flags.commit_type_provided,
            'commit_type',
            str(getattr(args, 'commit_type', None) or ''),
        ),
        (payload.files_changed, 'files', payload.files),
    )
    for include, key, value in optional_fields:
        if include:
            event[key] = value
    event.update(payload.kernel_metadata)
    if flags.transitions_provided:
        event['transitions'] = payload.transition_rows
    return event
