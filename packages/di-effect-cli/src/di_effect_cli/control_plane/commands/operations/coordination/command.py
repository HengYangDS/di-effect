"""Coordination lifecycle command handlers.

Responsibility: mutate persisted coordination runtime state through explicit operator actions.
Usage: call run_coord_ack() from CLI wiring to acknowledge current coordination debt.
Boundary: updates only runtime coordination metadata and emits one coordination event.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.commands.operations.coordination.closeout import (
    coordination_claim_close_first_resolution,
)
from di_effect_cli.control_plane.commands.operations.coordination.context_scope import (
    coordination_scope_refs,
)
from di_effect_cli.control_plane.commands.operations.coordination.context_scope import (
    coordination_scope_subject_ids,
)
from di_effect_cli.control_plane.commands.operations.coordination.ownership import (
    blocked_coordination_claim_actions,
)
from di_effect_cli.control_plane.commands.operations.coordination.ownership import (
    blocked_coordination_claim_message,
)
from di_effect_cli.control_plane.commands.operations.coordination.reporting import (
    coordination_ack_details,
)
from di_effect_cli.control_plane.commands.operations.coordination.reporting import (
    coordination_claim_report_details,
)
from di_effect_cli.control_plane.commands.operations.coordination.scope import coordination_peer_ids
from di_effect_cli.control_plane.commands.operations.coordination.scope import coordination_task_ids
from di_effect_cli.control_plane.commands.operations.observation.command import (
    finalize_agent_observation_sync,
)
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_awareness,
)
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_agent_mutation_gate,
)
from di_effect_cli.control_plane.commands.operations.observation.command import (
    resolve_observation_gate_awareness,
)
from di_effect_cli.control_plane.core.constants import AGENT_ID_REQUIRED_MESSAGE
from di_effect_cli.control_plane.core.identity import get_agent_id
from di_effect_cli.control_plane.core.worktree import checkout_single_writer_error
from di_effect_cli.control_plane.io.output import fail
from di_effect_cli.control_plane.io.paths import get_paths
from di_effect_cli.control_plane.state.analysis.awareness.model import (
    coordination_action_is_actionable_for_agent,
)
from di_effect_cli.control_plane.state.analysis.control.snapshot import (
    resolve_control_plane_snapshot,
)
from di_effect_cli.control_plane.state.runtime.coordination import ack_coordination_actions
from di_effect_cli.control_plane.state.runtime.coordination import claim_coordination_actions
from di_effect_cli.control_plane.state.runtime.coordination import sync_coordination_runtime
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    coordination_action_blocking_claim_owner,
)
from di_effect_cli.control_plane.state.runtime.coordination_claims import coordination_action_key
from di_effect_cli.control_plane.state.runtime.observation import ack_agent_observation
from di_effect_cli.control_plane.state.runtime.observation import project_agent_awareness
from di_effect_cli.control_plane.state.storage.events import append_event
from di_effect_cli.control_plane.state.views.board import sync_control_plane_views
from di_effect_cli.control_plane.state.views.coordination.rendering import (
    coordination_action_sections,
)
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_tooling.cli.reporting.output import emit_report
from di_effect_tooling.cli.reporting.presentation import render_report_payload
from di_effect_tooling.repo.runtime.arguments.namespace import RuntimeNamespace

# ============================================================================
# Public API
# ============================================================================


def run_coord_ack(args: RuntimeNamespace) -> int:
    """Acknowledge one or more current coordination actions for the active agent."""
    paths, exit_code = _shared_paths_or_exit()
    if exit_code is not None:
        return exit_code
    agent_id = str(get_agent_id(args) or '').strip()
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    snapshot = resolve_control_plane_snapshot(paths=paths)
    sync_coordination_runtime(snapshot, paths=paths, enforce_single_writer=False)
    selection, exit_code = _resolve_coordination_match_selection(
        args,
        snapshot=snapshot,
        agent_id=agent_id,
        action_label='coordination acknowledgement',
    )
    if exit_code is not None or selection is None:
        return int(exit_code or 1)
    matched_actions = selection.matched_actions
    if _multiple_coordination_matches(selection.filters, matched_actions):
        return fail(
            'Multiple coordination actions match. Narrow with --task, --peer, --kind, or use --all.'
        )
    note = str(getattr(args, 'note', '') or '').strip()
    acknowledged = ack_coordination_actions(
        matched_actions,
        actor_agent_id=agent_id,
        note=note,
        paths=paths,
        enforce_single_writer=False,
    )
    if not acknowledged:
        return fail('No coordination actions were acknowledged.')
    _append_coordination_event(
        'coordination.ack',
        acknowledged,
        agent_id=agent_id,
        note=note,
        paths=paths,
    )
    task_ids = coordination_task_ids(acknowledged)
    _finalize_coordination_mutation(
        agent_id=agent_id,
        paths=paths,
        coordination_task_ids=task_ids,
    )
    refreshed_snapshot = resolve_control_plane_snapshot(paths=paths)
    refreshed_awareness = resolve_agent_awareness(
        refreshed_snapshot,
        agent_id,
        action_label='coordination acknowledgement report',
        coordination_task_ids=task_ids,
        extra_context_refs=coordination_scope_refs(acknowledged),
    )
    ack_rows: List[Tuple[str, object]] = [
        ('Agent', agent_id),
        ('Acknowledged actions', len(acknowledged)),
        ('Tasks', ', '.join(task_ids)),
        ('Peers', ', '.join(coordination_peer_ids(acknowledged, agent_id=agent_id))),
        ('Note', note),
    ]
    sections = coordination_action_sections(
        rows=ack_rows,
        awareness=refreshed_awareness,
        agent_id=agent_id,
        task_id=task_ids[0] if task_ids else '',
        details=coordination_ack_details(acknowledged),
    )
    emit_report(
        render_report_payload('Coordination Acknowledged', sections),
        report_type='coordination_ack',
        report_title='Coordination Acknowledged',
        report_sections=sections,
    )
    return 0


def run_coord_claim(args: RuntimeNamespace) -> int:
    """Claim one or more current actionable coordination actions for the active agent."""
    paths, exit_code = _shared_paths_or_exit()
    if exit_code is not None:
        return exit_code
    agent_id = str(get_agent_id(args) or '').strip()
    if not agent_id:
        return fail(AGENT_ID_REQUIRED_MESSAGE)
    snapshot = resolve_control_plane_snapshot(paths=paths)
    sync_coordination_runtime(snapshot, paths=paths, enforce_single_writer=False)
    note = str(getattr(args, 'note', '') or '').strip()
    claim_selection, exit_code = _coordination_claim_selection(
        args,
        snapshot=snapshot,
        agent_id=agent_id,
    )
    if exit_code is not None or claim_selection is None:
        return int(exit_code or 1)
    matched_actions = claim_selection.matched_actions
    force = claim_selection.force
    close_first_resolution = coordination_claim_close_first_resolution(
        snapshot=snapshot,
        awareness=claim_selection.awareness,
        agent_id=agent_id,
        matched_actions=matched_actions,
        force=force,
    )
    if close_first_resolution.error:
        return fail(close_first_resolution.error)
    matched_actions = close_first_resolution.matched_actions
    deferred_close_first_actions = close_first_resolution.deferred_actions
    tail_close_entries = close_first_resolution.tail_close_entries
    blocked_claim_actions = (
        [] if force else blocked_coordination_claim_actions(matched_actions, agent_id=agent_id)
    )
    claim_targets = (
        list(matched_actions)
        if force
        else [
            action
            for action in matched_actions
            if not coordination_action_blocking_claim_owner(action, agent_id=agent_id)
        ]
    )
    target_error = _coordination_claim_target_error(
        claim_targets,
        blocked_claim_actions=blocked_claim_actions,
        agent_id=agent_id,
    )
    if target_error:
        return fail(target_error)
    claimed = claim_coordination_actions(
        claim_targets,
        actor_agent_id=agent_id,
        note=note,
        force=force,
        paths=paths,
        enforce_single_writer=False,
    )
    claim_error = _coordination_claim_result_error(
        claimed,
        blocked_claim_actions=blocked_claim_actions,
        agent_id=agent_id,
    )
    if claim_error:
        return fail(claim_error)
    _append_coordination_event(
        'coordination.claim',
        claimed,
        agent_id=agent_id,
        note=note,
        paths=paths,
    )
    task_ids = coordination_task_ids(claimed)
    _finalize_coordination_mutation(
        agent_id=agent_id,
        paths=paths,
        coordination_task_ids=task_ids,
    )
    refreshed_snapshot = resolve_control_plane_snapshot(paths=paths)
    refreshed_awareness = resolve_agent_awareness(
        refreshed_snapshot,
        agent_id,
        action_label='coordination claim report',
        coordination_task_ids=task_ids,
        extra_context_refs=coordination_scope_refs(claimed),
    )
    reclaimed_actions = [
        action for action in claimed if str(action.get('reclaimed_from_agent_id') or '').strip()
    ]
    report_rows: List[Tuple[str, object]] = [
        ('Agent', agent_id),
        ('Claimed actions', len(claimed)),
        ('Reclaimed actions', len(reclaimed_actions)),
        ('Skipped active peer claims', len(blocked_claim_actions)),
    ]
    if deferred_close_first_actions:
        report_rows.append(('Deferred close-first actions', len(deferred_close_first_actions)))
    report_rows.extend(
        [
            ('Tasks', ', '.join(task_ids)),
            ('Peers', ', '.join(coordination_peer_ids(claimed, agent_id=agent_id))),
            ('Note', note),
        ]
    )
    sections = coordination_action_sections(
        rows=report_rows,
        awareness=refreshed_awareness,
        agent_id=agent_id,
        task_id=task_ids[0] if task_ids else '',
        details=coordination_claim_report_details(
            claimed,
            blocked_claim_actions=blocked_claim_actions,
            deferred_close_first_actions=deferred_close_first_actions,
            agent_id=agent_id,
            tail_close_entries=tail_close_entries,
        ),
    )
    emit_report(
        render_report_payload('Coordination Claimed', sections),
        report_type='coordination_claim',
        report_title='Coordination Claimed',
        report_sections=sections,
    )
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


def _dict_items(value: object) -> List[Dict[str, Any]]:
    """Return dictionary entries from one dynamic JSON-like list."""
    if not isinstance(value, list):
        return []
    return [
        {str(key): item_value for key, item_value in item.items()}
        for item in value
        if isinstance(item, dict)
    ]


def _coordination_claim_selection(
    args: RuntimeNamespace,
    *,
    snapshot: object,
    agent_id: str,
) -> Tuple[Optional[RuntimeNamespace], Optional[int]]:
    """Return filtered coordination-claim actions after observation gating."""
    force = bool(getattr(args, 'force', False))
    selection, exit_code = _resolve_coordination_match_selection(
        args,
        snapshot=snapshot,
        agent_id=agent_id,
        action_label='coordination claim',
        actionable_only=True,
        force=force,
    )
    if exit_code is not None or selection is None:
        return None, exit_code
    matched_actions = selection.matched_actions
    if _multiple_coordination_matches(selection.filters, matched_actions):
        return (
            None,
            fail(
                'Multiple coordination actions match. Narrow with --task, --peer, --kind, or use --all.'
            ),
        )
    return (
        RuntimeNamespace(
            force=force,
            awareness=selection.awareness,
            matched_actions=matched_actions,
        ),
        None,
    )


def _finalize_coordination_mutation(
    *,
    agent_id: str,
    paths: object,
    coordination_task_ids: object = (),
) -> None:
    """Acknowledge one coordination mutation and refresh derived views."""
    finalize_agent_observation_sync(
        agent_id,
        paths=paths,
        resolve_snapshot_fn=resolve_control_plane_snapshot,
        ack_observation_fn=ack_agent_observation,
        sync_control_plane_views_fn=sync_control_plane_views,
        coordination_task_ids=coordination_task_ids,
        preserve_empty_task_ids=True,
    )


def _resolve_coordination_match_selection(
    args: RuntimeNamespace,
    *,
    snapshot: object,
    agent_id: str,
    action_label: str,
    actionable_only: bool = False,
    force: bool = False,
) -> Tuple[Optional[RuntimeNamespace], Optional[int]]:
    """Return matched coordination actions after one observation-gated refresh."""
    filters = _coordination_match_filters(args)
    no_match_error = _coordination_no_match_error(actionable_only=actionable_only)
    awareness = resolve_agent_awareness(
        snapshot,
        agent_id,
        surface='selection',
        project_awareness_fn=project_agent_awareness,
    )
    matched_actions = _matching_coordination_actions(
        awareness,
        agent_id=agent_id,
        task_id=filters.task_id,
        peer_agent_id=filters.peer_agent_id,
        kind=filters.kind,
        actionable_only=actionable_only,
    )
    if not matched_actions:
        return None, fail(no_match_error)
    mutation_gate = resolve_agent_mutation_gate(
        snapshot,
        agent_id,
        action_label=action_label,
        coordination_task_ids=coordination_task_ids(matched_actions),
        extra_context_refs=coordination_scope_refs(matched_actions),
        force=force,
        require_current_heartbeat=True,
        project_awareness_fn=project_agent_awareness,
    )
    if mutation_gate['error']:
        return None, fail(str(mutation_gate['error']))
    awareness = resolve_observation_gate_awareness(mutation_gate, surface='selection')
    matched_actions = _matching_coordination_actions(
        awareness,
        agent_id=agent_id,
        task_id=filters.task_id,
        peer_agent_id=filters.peer_agent_id,
        kind=filters.kind,
        actionable_only=actionable_only,
    )
    if not matched_actions:
        return None, fail(no_match_error)
    return (
        RuntimeNamespace(
            awareness=awareness,
            filters=filters,
            matched_actions=matched_actions,
        ),
        None,
    )


def _coordination_match_filters(args: RuntimeNamespace) -> RuntimeNamespace:
    """Return normalized coordination filter tokens for one CLI invocation."""
    return RuntimeNamespace(
        task_id=str(getattr(args, 'task_id', '') or '').strip(),
        peer_agent_id=str(getattr(args, 'peer_agent_id', '') or '').strip(),
        kind=str(getattr(args, 'kind', '') or '').strip(),
        select_all=bool(getattr(args, 'all', False)),
    )


def _coordination_no_match_error(*, actionable_only: bool) -> str:
    """Return the canonical no-match error for coordination selection."""
    if actionable_only:
        return 'No actionable coordination actions match the current filters.'
    return 'No coordination actions match the current filters.'


def _multiple_coordination_matches(
    filters: RuntimeNamespace,
    matched_actions: List[Dict[str, object]],
) -> bool:
    """Return whether ambiguous unfiltered coordination matches remain."""
    return bool(
        not filters.select_all
        and not filters.task_id
        and not filters.peer_agent_id
        and not filters.kind
        and len(matched_actions) > 1
    )


def _coordination_claim_target_error(
    claim_targets: List[Dict[str, object]],
    *,
    blocked_claim_actions: List[Dict[str, object]],
    agent_id: str,
) -> str:
    """Return the blocking error for one coordination-claim target selection."""
    if claim_targets or not blocked_claim_actions:
        return ''
    return blocked_coordination_claim_message(blocked_claim_actions, agent_id=agent_id)


def _coordination_claim_result_error(
    claimed: List[Dict[str, object]],
    *,
    blocked_claim_actions: List[Dict[str, object]],
    agent_id: str,
) -> str:
    """Return one error when claiming coordination actions produced no result."""
    if claimed:
        return ''
    if blocked_claim_actions:
        return blocked_coordination_claim_message(blocked_claim_actions, agent_id=agent_id)
    return 'No coordination actions were claimed.'


def _shared_paths_or_exit() -> Tuple[object, Optional[int]]:
    """Return resolved paths and one fail exit code for shared-checkout conflicts."""
    paths = get_paths()
    session_error = checkout_single_writer_error(paths.root)
    if not session_error:
        return paths, None
    return paths, fail(session_error)


def _matching_coordination_actions(
    awareness: Dict[str, Any],
    *,
    agent_id: str,
    task_id: str,
    peer_agent_id: str,
    kind: str,
    actionable_only: bool = False,
) -> List[Dict[str, Any]]:
    actions: List[Dict[str, Any]] = []
    for action in _dict_items(awareness.get('coordination_actions')):
        agent_ids = list_tokens(action.get('agent_ids'))
        if agent_id and agent_id not in agent_ids:
            continue
        if task_id and task_id not in list_tokens(action.get('task_ids')):
            continue
        if peer_agent_id and peer_agent_id not in agent_ids:
            continue
        if kind and str(action.get('kind') or '').strip() != kind:
            continue
        if actionable_only and not coordination_action_is_actionable_for_agent(
            action,
            agent_id=agent_id,
        ):
            continue
        actions.append(action)
    return actions


def _append_coordination_event(
    event_type: str,
    actions: List[Dict[str, object]],
    *,
    agent_id: str,
    note: str,
    paths: object,
) -> None:
    task_ids = coordination_task_ids(actions)
    peer_agent_ids = coordination_peer_ids(actions, agent_id=agent_id)
    subject_ids = coordination_scope_subject_ids(actions)
    refs = coordination_scope_refs(actions)
    event = {
        'type': event_type,
        'agent': agent_id,
        'coordination_keys': [
            coordination_action_key(action) for action in actions if coordination_action_key(action)
        ],
        'coordination_kinds': sorted(
            {
                str(action.get('kind') or '').strip()
                for action in actions
                if str(action.get('kind') or '').strip()
            }
        ),
        'peer_agent_ids': peer_agent_ids,
    }
    if task_ids:
        event['task_id'] = task_ids[0]
        if len(task_ids) > 1:
            event['related_task_ids'] = task_ids[1:]
    if subject_ids:
        event['subject_ids'] = subject_ids
    if refs:
        event['refs'] = refs
    reclaimed_from_agent_ids = sorted(
        {
            str(action.get('reclaimed_from_agent_id') or '').strip()
            for action in actions
            if str(action.get('reclaimed_from_agent_id') or '').strip()
        }
    )
    if reclaimed_from_agent_ids:
        event['reclaimed_from_agent_ids'] = reclaimed_from_agent_ids
    if note:
        event['note'] = note
    append_event(event, paths=paths)
