"""Task file-sync helpers.

Responsibility: Execute task file synchronization flows while keeping `tasks.py` focused.
Usage: Import from the canonical task command module for the public `run_files` entrypoint.
Boundary: Owns the dependency-injected file-sync runner and its local validation helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Union

from di_effect_cli.control_plane.payload.coercion import object_list
from di_effect_cli.control_plane.payload.coercion import object_record_map
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def run_files_with_deps(args: RuntimeNamespace, *, deps: DynamicValue) -> int:
    """Sync task file lists from CLI input or git status."""
    paths, exit_code = deps.shared_paths_or_exit()
    if exit_code is not None:
        return exit_code
    agent_id = deps.get_agent_id(args)
    if not agent_id:
        return deps.fail(deps.AGENT_ID_REQUIRED_MESSAGE)
    snapshot = deps.resolve_control_plane_snapshot(paths=paths)
    tasks = object_record_map(snapshot.tasks)
    leases = object_record_map(snapshot.leases)
    target_task_ids = _resolve_target_task_ids(args, deps=deps, agent_id=agent_id, leases=leases)
    if isinstance(target_task_ids, str):
        return deps.fail(target_task_ids)
    if args.from_git and len(target_task_ids) > 1:
        return deps.fail('Refusing to apply git status files to multiple tasks. Use --task.')
    for task_id in target_task_ids:
        validation_error = _validate_file_sync_task(
            task_id,
            args=args,
            deps=deps,
            snapshot=snapshot,
            tasks=tasks,
            leases=leases,
            agent_id=agent_id,
        )
        if validation_error:
            return deps.fail(validation_error)
    updated = 0
    for task_id in target_task_ids:
        files = _resolve_task_files(
            args, deps=deps, paths=paths, existing=tasks[task_id].get('files')
        )
        if isinstance(files, str):
            return deps.fail(files)
        event = {
            'type': 'task.update',
            'agent': agent_id,
            'task_id': task_id,
            'files': files,
        }
        deps.append_event(event, paths=paths)
        updated += 1
    deps.finalize_task_mutation(
        agent_id=str(agent_id or '').strip(),
        paths=paths,
        coordination_task_ids=target_task_ids,
    )
    if not args.quiet:
        deps.emit_task_report(
            'Task Files Updated',
            rows=[('Tasks updated', updated), ('Requested tasks', len(target_task_ids))],
            bullets=sorted(target_task_ids),
        )
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_target_task_ids(
    args: RuntimeNamespace,
    *,
    deps: DynamicValue,
    agent_id: str,
    leases: Dict[str, Dict[str, object]],
) -> Union[List[str], str]:
    """Return explicit or leased task ids, or one failure message."""
    if args.task_id:
        return [args.task_id]
    agent_leases = deps.leases_for_agent(agent_id, leases)
    if not agent_leases:
        return f'No leases found for agent {agent_id}.'
    if args.all or len(agent_leases) == 1:
        return [
            str(lease.get('task_id') or '').strip()
            for lease in agent_leases
            if str(lease.get('task_id') or '').strip()
        ]
    summary = ', '.join(
        sorted(
            str(lease.get('task_id') or '').strip()
            for lease in agent_leases
            if str(lease.get('task_id') or '').strip()
        )
    )
    return f'Multiple leases found. Use --task or --all. Leases: {summary}'


def _validate_file_sync_task(
    task_id: str,
    *,
    args: RuntimeNamespace,
    deps: DynamicValue,
    snapshot: DynamicValue,
    tasks: Dict[str, Dict[str, object]],
    leases: Dict[str, Dict[str, object]],
    agent_id: str,
) -> str:
    """Return one validation failure for a target task, if any."""
    error = deps.validate_task_id(task_id)
    if error:
        return error
    if task_id not in tasks:
        return f'Task {task_id} not found. Use task add first.'
    lease = leases.get(task_id)
    if lease and lease.get('agent') != agent_id and not args.force:
        return 'Task {} is leased to {}. Use --force to proceed.'.format(
            task_id,
            lease.get('agent'),
        )
    if lease and lease.get('stale') and not args.force:
        return f'Lease for {task_id} is stale. Use --force to proceed.'
    observation_error = deps.task_mutation_observation_error(
        snapshot,
        agent_id=str(agent_id or '').strip(),
        task_id=task_id,
        action_label=f'task file sync for {task_id}',
        force=bool(args.force),
        force_available=True,
    )
    return str(observation_error or '')


def _resolve_task_files(
    args: RuntimeNamespace,
    *,
    deps: DynamicValue,
    paths: RuntimeNamespace,
    existing: object,
) -> Union[List[str], str]:
    """Return merged task files for one update, or one failure message."""
    files = deps.normalize_files(args.files)
    if args.from_git:
        files = deps.merge_files(files, deps.git_status_files(cwd=paths.root))
    if not files:
        return 'No files to record. Provide --files or use --from-git.'
    return deps.merge_files(object_list(existing), files)
