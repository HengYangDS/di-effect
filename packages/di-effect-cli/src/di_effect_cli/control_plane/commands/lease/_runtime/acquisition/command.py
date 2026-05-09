"""Runtime for control-plane lease acquisition.

Responsibility: execute lease-acquire flow orchestration and reporting helpers.
Usage: import from ``leases`` with explicit dependency assembly for patchable command seams.
Boundary: lease-acquire runtime only; public command surface stays in ``leases``.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.commands.operations.observation.command import (
    finalize_agent_observation_sync,
)
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.normalize.tokens.sequences.text import sorted_text_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_core.normalize.tokens.text import text_token_in
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def run_lease_acquire(args: RuntimeNamespace, *, deps: RuntimeNamespace) -> int:
    """Handle the CLI lease-acquire command with explicit dependency injection."""
    context, exit_code = _resolve_lease_acquire_context(args, deps=deps)
    if exit_code is not None:
        return exit_code
    if context is None:
        return deps.fail('Lease acquire context resolution failed unexpectedly.')
    agent_id = context.agent_id
    initial_snapshot = context.initial_snapshot
    paths = context.paths
    force_note = deps.normalized_force_note(getattr(args, 'force_note', ''))
    mutation_gate = _lease_acquire_mutation_gate(args, agent_id, initial_snapshot, deps=deps)
    preflight_exit = _lease_acquire_preflight_exit(
        args=args,
        initial_snapshot=initial_snapshot,
        agent_id=agent_id,
        paths=paths,
        force_note=force_note,
        mutation_gate=mutation_gate,
        deps=deps,
    )
    if preflight_exit is not None:
        return preflight_exit
    deps.refresh_agent_presence(agent_id, snapshot=initial_snapshot)
    force_override_reasons = _lease_acquire_force_override_reasons(
        args,
        agent_id,
        initial_snapshot,
        mutation_gate,
        deps=deps,
    )
    result = deps.acquire_task_lease(
        args.task_id,
        agent_id,
        args.ttl_minutes,
        force=args.force,
        paths=paths,
        force_override_reasons=force_override_reasons,
        force_note=force_note,
    )
    if result != 0:
        return result
    detail_lines, snapshot = _complete_lease_acquire(
        args=args,
        agent_id=agent_id,
        paths=paths,
        force_override_reasons=force_override_reasons,
        force_note=force_note,
        deps=deps,
    )
    if bool(getattr(args, 'quiet', False)):
        return result
    _emit_lease_acquired_report(args, agent_id, snapshot, detail_lines, deps=deps)
    return result


# ============================================================================
# Private Helpers
# ============================================================================


def _resolve_lease_acquire_context(
    args: RuntimeNamespace,
    *,
    deps: RuntimeNamespace,
) -> Tuple[Optional[RuntimeNamespace], Optional[int]]:
    """Return validated lease-acquire runtime context or one fail exit code."""
    paths, exit_code = deps.shared_paths_or_exit(deps=deps.lease_support_deps)
    if exit_code is not None:
        return None, exit_code
    error = deps.validate_task_id(args.task_id)
    if error:
        return None, deps.fail(error)
    agent_id = deps.get_agent_id(args)
    if not agent_id:
        return None, deps.fail(deps.agent_id_required_message)
    initial_snapshot = deps.resolve_control_plane_snapshot(paths=paths)
    if args.task_id not in initial_snapshot.tasks and not deps.task_exists(args.task_id):
        return None, deps.fail('Task not found. Use task add first.')
    return (
        RuntimeNamespace(
            agent_id=agent_id,
            initial_snapshot=initial_snapshot,
            paths=paths,
        ),
        None,
    )


def _lease_acquire_mutation_gate(
    args: RuntimeNamespace,
    agent_id: str,
    initial_snapshot: DynamicValue,
    *,
    deps: RuntimeNamespace,
) -> dict:
    """Return the unified mutation gate payload for one lease-acquire attempt."""
    return deps.resolve_agent_mutation_gate(
        initial_snapshot,
        text_token(agent_id),
        action_label=f'lease acquisition for task {args.task_id}',
        coordination_task_ids=[args.task_id],
        force=bool(getattr(args, 'force', False)),
        require_current_heartbeat=True,
        project_awareness_fn=deps.project_agent_awareness,
    )


def _lease_acquire_preflight_exit(
    *,
    args: RuntimeNamespace,
    initial_snapshot: DynamicValue,
    agent_id: str,
    paths: DynamicValue,
    force_note: str,
    mutation_gate: dict,
    deps: RuntimeNamespace,
) -> Optional[int]:
    """Return one preflight exit code when lease acquisition cannot proceed."""
    force_note_error = deps.lease_force_note_error(
        force=bool(getattr(args, 'force', False)),
        force_note=force_note,
    )
    if force_note_error:
        return deps.fail(force_note_error)
    if mutation_gate['error']:
        return deps.fail(str(mutation_gate['error']))
    return deps.maybe_bootstrap_lease_acquire(
        args=args,
        agent_id=agent_id,
        task=initial_snapshot.tasks.get(args.task_id),
        paths=paths,
        deps=deps.lease_support_deps,
    )


def _lease_acquire_force_override_reasons(
    args: RuntimeNamespace,
    agent_id: str,
    initial_snapshot: DynamicValue,
    mutation_gate: dict,
    *,
    deps: RuntimeNamespace,
) -> List[str]:
    """Return normalized force-override reasons for one acquire attempt."""
    if not bool(getattr(args, 'force', False)):
        return []
    force_override_reasons: List[str] = []
    agent_view = mutation_gate.get('agent_view') or {}
    if text_token_in(
        agent_view.get('observation_state'),
        ('lagging', 'missing-heartbeat', 'stale-heartbeat'),
    ):
        force_override_reasons.append('observation-override')
    force_override_reasons = deps.merge_unique_tokens(
        force_override_reasons,
        deps.lease_force_override_reasons(
            task_id=args.task_id,
            agent_id=agent_id,
            snapshot=initial_snapshot,
            awareness=deps.resolve_observation_gate_awareness(
                mutation_gate,
                surface='selection',
            ),
            deps=deps.lease_support_deps,
        ),
    )
    return force_override_reasons or ['explicit-force']


def _complete_lease_acquire(
    *,
    args: RuntimeNamespace,
    agent_id: str,
    paths: DynamicValue,
    force_override_reasons: List[str],
    force_note: str,
    deps: RuntimeNamespace,
) -> Tuple[List[str], DynamicValue]:
    """Run post-acquire side effects and return detail lines with final snapshot."""
    detail_lines = _force_detail_lines(force_override_reasons, force_note)
    _append_sync_file_detail(args, agent_id, paths, detail_lines, deps=deps)
    snapshot = deps.resolve_control_plane_snapshot(paths=paths)
    _claim_acquired_task_coordination_debt(
        args,
        agent_id,
        paths,
        snapshot,
        detail_lines,
        deps=deps,
    )
    finalize_agent_observation_sync(
        agent_id=agent_id,
        paths=paths,
        resolve_snapshot_fn=deps.resolve_control_plane_snapshot,
        ack_observation_fn=deps.ack_agent_observation,
        sync_control_plane_views_fn=deps.sync_control_plane_views,
    )
    return detail_lines, deps.resolve_control_plane_snapshot(paths=paths)


def _force_detail_lines(force_override_reasons: List[str], force_note: str) -> List[str]:
    """Return user-facing detail lines for force metadata."""
    detail_lines: List[str] = []
    if force_override_reasons:
        detail_lines.append('Force override: {}.'.format(', '.join(force_override_reasons)))
    if force_note:
        detail_lines.append(f'Force note: {force_note}.')
    return detail_lines


def _append_sync_file_detail(
    args: RuntimeNamespace,
    agent_id: str,
    paths: DynamicValue,
    detail_lines: List[str],
    *,
    deps: RuntimeNamespace,
) -> None:
    """Append task-file sync detail lines when lease acquire requests git status sync."""
    if not bool(getattr(args, 'sync_files', False)):
        return
    files = deps.git_status_files(cwd=paths.root)
    if not files:
        detail_lines.append('No git status files found for sync.')
        return
    event = {
        'type': 'task.update',
        'agent': agent_id,
        'task_id': args.task_id,
        'files': files,
    }
    deps.append_event(event, paths=paths)
    deps.sync_control_plane_views(snapshot=deps.resolve_control_plane_snapshot(paths=paths))
    detail_lines.append(
        'Synced git status files into task update event: {}.'.format(', '.join(files[:8]))
    )


def _claim_acquired_task_coordination_debt(
    args: RuntimeNamespace,
    agent_id: str,
    paths: DynamicValue,
    snapshot: DynamicValue,
    detail_lines: List[str],
    *,
    deps: RuntimeNamespace,
) -> DynamicValue:
    """Claim coordination debt for the acquired task and return fresh snapshot state."""
    claimed_actions = deps.claim_coordination_actions_for_task(
        agent_id=agent_id,
        snapshot=snapshot,
        task_id=args.task_id,
        paths=paths,
        deps=deps.lease_support_deps,
    )
    if not claimed_actions:
        return snapshot
    detail_lines.append(
        'Claimed coordination debt: {}.'.format(', '.join(_claimed_action_kinds(claimed_actions)))
    )
    return deps.resolve_control_plane_snapshot(paths=paths)


def _claimed_action_kinds(claimed_actions: List[dict]) -> List[str]:
    """Return sorted unique coordination action kinds."""
    return sorted_text_tokens([action.get('kind') for action in claimed_actions])


def _emit_lease_acquired_report(
    args: RuntimeNamespace,
    agent_id: str,
    snapshot: DynamicValue,
    detail_lines: List[str],
    *,
    deps: RuntimeNamespace,
) -> None:
    """Emit the final coordination report for a successful lease acquire."""
    deps.emit_coordination_action_report(
        'Lease Acquired',
        rows=[
            ('Task', args.task_id),
            ('Agent', agent_id),
            ('TTL (min)', args.ttl_minutes),
            ('Sync files', bool(args.sync_files)),
        ],
        snapshot=snapshot,
        agent_id=agent_id,
        task_id=args.task_id,
        details=detail_lines,
    )
