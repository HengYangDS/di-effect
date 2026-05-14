"""Lease note and touch command implementations.

Responsibility: Execute note and touch command side effects against the control plane.
Usage: Called from lease command wrappers with explicit dependency injection.
Boundary: Mutates only note, heartbeat, and lease-touch surfaces passed in through injected deps.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Tuple

from di_effect_cli.control_plane.commands.operations.observation.command import (
    finalize_agent_observation_sync,
)
from di_effect_compat.typing.dynamic import DynamicValue
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Public API
# ============================================================================


def run_note(args: DynamicValue, *, deps: DynamicValue) -> int:
    """Run one lease note mutation with observation gating."""
    paths, exit_code = deps.shared_paths_or_exit(deps=deps)
    if exit_code is not None:
        return exit_code
    agent_id = deps.get_agent_id(args)
    if not agent_id:
        return deps.fail(deps.AGENT_ID_REQUIRED_MESSAGE)
    try:
        task_id, related_task_ids, refs, kind = _resolve_note_inputs(args, deps=deps)
    except ValueError as exc:
        return deps.fail(str(exc))
    note_task_ids = _note_task_ids(task_id, related_task_ids)
    primary_task_id = _primary_task_id(task_id, related_task_ids)
    observation_error = _resolve_note_observation_error(
        deps=deps,
        paths=paths,
        agent_id=text_token(agent_id),
        primary_task_id=primary_task_id,
        note_task_ids=note_task_ids,
        refs=refs,
    )
    if observation_error:
        return deps.fail(observation_error)
    deps.append_event(
        _build_note_event(
            agent_id=agent_id,
            message=args.message,
            kind=kind,
            task_id=task_id,
            related_task_ids=related_task_ids,
            refs=refs,
        ),
        paths=paths,
    )
    _finalize_observation_mutation(
        agent_id,
        paths=paths,
        coordination_task_ids=note_task_ids,
        extra_context_refs=refs,
        deps=deps,
    )
    if bool(getattr(args, 'quiet', False)):
        return 0
    _emit_note_report(
        args=args,
        deps=deps,
        paths=paths,
        agent_id=agent_id,
        kind=kind,
        task_id=task_id,
        related_task_ids=related_task_ids,
        refs=refs,
        primary_task_id=primary_task_id,
        note_task_ids=note_task_ids,
    )
    return 0


def run_touch(args: DynamicValue, *, deps: DynamicValue) -> int:
    """Run one lease touch mutation with observation gating."""
    agent_id = text_token(deps.get_agent_id(args))
    paths, exit_code = deps.shared_paths_or_exit(current_agent_id=agent_id, deps=deps)
    if exit_code is not None:
        return exit_code
    error = deps.validate_task_id(args.task_id)
    if error:
        return deps.fail(error)
    if agent_id:
        snapshot = deps.resolve_control_plane_snapshot(paths=paths)
        mutation_gate = deps.resolve_agent_mutation_gate(
            snapshot,
            agent_id,
            action_label=f'lease touch for task {args.task_id}',
            coordination_task_ids=[args.task_id],
            force=False,
            force_available=False,
            require_current_heartbeat=True,
            project_awareness_fn=deps.project_agent_awareness,
        )
        if mutation_gate['error']:
            return deps.fail(str(mutation_gate['error']))
    lease_path = paths.leases_dir / f'{args.task_id}.lock'
    if not lease_path.exists():
        return deps.fail('Lease not found.')
    try:
        deps.touch_lease_file(lease_path, paths=paths, current_agent_id=agent_id)
    except OSError:
        return deps.fail('Failed to touch lease.')
    deps.append_event(
        {
            'type': 'note',
            'agent': agent_id or 'unknown',
            'task_id': args.task_id,
            'message': 'touched lease',
        },
        paths=paths,
    )
    if agent_id:
        _finalize_observation_mutation(
            agent_id,
            paths=paths,
            coordination_task_ids=[args.task_id],
            deps=deps,
        )
        return 0
    deps.sync_control_plane_views(snapshot=deps.resolve_control_plane_snapshot(paths=paths))
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _finalize_observation_mutation(
    agent_id: str,
    *,
    paths: DynamicValue,
    coordination_task_ids: object = (),
    extra_context_refs: object = (),
    deps: DynamicValue,
) -> None:
    """Acknowledge the latest mutation so the writer does not lag itself."""
    finalize_agent_observation_sync(
        agent_id,
        paths=paths,
        resolve_snapshot_fn=deps.resolve_control_plane_snapshot,
        ack_observation_fn=deps.ack_agent_observation,
        sync_control_plane_views_fn=deps.sync_control_plane_views,
        coordination_task_ids=coordination_task_ids,
        extra_context_refs=extra_context_refs,
        preserve_empty_task_ids=True,
        preserve_empty_context_refs=True,
    )


def _resolve_note_inputs(
    args: DynamicValue, *, deps: DynamicValue
) -> Tuple[str, List[str], List[str], str]:
    """Normalize note command input surfaces and validate primary task IDs."""
    task_id = text_token(getattr(args, 'task_id', ''))
    if task_id:
        error = deps.validate_task_id(task_id)
        if error:
            raise ValueError(error)
    try:
        related_task_ids = deps.normalize_task_ids(
            getattr(args, 'related_task', None),
            strict=True,
        )
    except ValueError as exc:
        message = f'Invalid related-task id. {exc}'
        raise ValueError(message) from exc
    refs = deps.normalize_context_refs(getattr(args, 'ref', None))
    kind = text_token(getattr(args, 'kind', 'note') or 'note').lower() or 'note'
    return task_id, related_task_ids, refs, kind


def _note_task_ids(task_id: str, related_task_ids: List[str]) -> List[str]:
    """Return coordination task ids touched by note mutation."""
    task_ids = [task_id] if task_id else []
    task_ids.extend(related_task_ids)
    return task_ids


def _primary_task_id(task_id: str, related_task_ids: List[str]) -> str:
    """Return the primary task identifier used in reports and observation gating."""
    return task_id or (related_task_ids[0] if related_task_ids else '')


def _resolve_note_observation_error(
    *,
    deps: DynamicValue,
    paths: DynamicValue,
    agent_id: str,
    primary_task_id: str,
    note_task_ids: List[str],
    refs: List[str],
) -> str:
    """Return one observation-gate error string, if note recording is blocked."""
    snapshot = deps.resolve_control_plane_snapshot(paths=paths)
    return deps.resolve_agent_mutation_error(
        snapshot,
        agent_id,
        action_label=(
            f'note recording for task {primary_task_id}' if primary_task_id else 'note recording'
        ),
        coordination_task_ids=note_task_ids,
        extra_context_refs=refs,
        force=False,
        force_available=False,
        require_current_heartbeat=True,
        project_awareness_fn=deps.project_agent_awareness,
    )


def _build_note_event(
    *,
    agent_id: str,
    message: str,
    kind: str,
    task_id: str,
    related_task_ids: List[str],
    refs: List[str],
) -> Dict[str, object]:
    """Return the event payload appended for note recording."""
    event: Dict[str, object] = {
        'type': 'note',
        'agent': agent_id,
        'message': message,
        'kind': kind,
    }
    if task_id:
        event['task_id'] = task_id
    if related_task_ids:
        event['related_task_ids'] = related_task_ids
    if refs:
        event['refs'] = refs
    return event


def _emit_note_report(
    *,
    args: DynamicValue,
    deps: DynamicValue,
    paths: DynamicValue,
    agent_id: str,
    kind: str,
    task_id: str,
    related_task_ids: List[str],
    refs: List[str],
    primary_task_id: str,
    note_task_ids: List[str],
) -> None:
    """Emit the human-facing note report after successful mutation."""
    snapshot = deps.resolve_control_plane_snapshot(paths=paths)
    deps.emit_coordination_action_report(
        'Note Recorded',
        rows=[
            ('Agent', agent_id),
            ('Kind', kind),
            ('Task', task_id),
            ('Related tasks', ', '.join(related_task_ids)),
            ('Refs', ', '.join(refs)),
        ],
        snapshot=snapshot,
        agent_id=agent_id,
        task_id=primary_task_id,
        details=[f'Message: {args.message}'],
        coordination_task_ids=note_task_ids,
        extra_context_refs=refs,
    )
