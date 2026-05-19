"""Task status command helpers.

Responsibility: implement task status-move command behavior for the public task surface.
Usage: imported by `tasks.py` so the public task command surface stays semantically grouped.
Boundary: Owns the dependency-injected status-move runner; sibling modules own other task flows.
"""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.typing.dynamic import DynamicValue
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def run_move_with_deps(args: RuntimeNamespace, *, deps: DynamicValue) -> int:
    """Move a task to a new control-plane status."""
    paths, exit_code = deps.shared_paths_or_exit()
    if exit_code is not None:
        return exit_code
    error = deps.validate_task_id(args.task_id)
    if error:
        return deps.fail(error)
    agent_id = deps.get_agent_id(args)
    if not agent_id:
        return deps.fail(deps.AGENT_ID_REQUIRED_MESSAGE)
    if not deps.task_exists(args.task_id):
        return deps.fail('Task not found. Use task add first.')
    reason = str(getattr(args, 'reason', '') or '').strip()
    status_reason_error = deps.blocked_status_reason_error(status=args.status, reason=reason)
    if status_reason_error:
        return deps.fail(status_reason_error)
    snapshot = deps.resolve_control_plane_snapshot(paths=paths)
    observation_error = deps.task_mutation_observation_error(
        snapshot,
        agent_id=str(agent_id or '').strip(),
        task_id=args.task_id,
        action_label=f'task status move for {args.task_id}',
        force=False,
        force_available=False,
    )
    if observation_error:
        return deps.fail(observation_error)
    event = {
        'type': 'task.move',
        'agent': agent_id,
        'task_id': args.task_id,
        'status': args.status,
    }
    if reason:
        event['reason'] = reason
    deps.append_event(event, paths=paths)
    deps.finalize_task_mutation(
        agent_id=str(agent_id or '').strip(),
        paths=paths,
        coordination_task_ids=[args.task_id],
    )
    return 0
