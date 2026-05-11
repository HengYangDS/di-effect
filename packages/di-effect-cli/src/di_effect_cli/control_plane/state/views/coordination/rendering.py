"""Human-facing coordination report helpers.

Responsibility: Render stable coordination report sections from already-derived awareness state.
Usage: Import from diagnostics or action commands that need readable collaboration output.
Boundary: Pure presentation only; no control-plane reads or mutation side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.core.text import preview_tokens
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    coordination_action_claim_status,
)
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    coordination_action_takeover_allowed,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.views import selected_agent_view
from di_effect_cli.control_plane.state.views.coordination.rendering_runtime.agent import (
    _agent_inbox_lines,
)
from di_effect_cli.control_plane.state.views.coordination.rendering_runtime.agent import (
    _candidate_coordination_lines,
)
from di_effect_cli.control_plane.state.views.coordination.rendering_runtime.agent import (
    _merge_agent_view,
)
from di_effect_cli.control_plane.state.views.coordination.rendering_runtime.agent import (
    _observation_lines,
)
from di_effect_cli.control_plane.state.views.coordination.rendering_runtime.agent import (
    _observed_marker,
)
from di_effect_cli.control_plane.state.views.coordination.rendering_runtime.agent import (
    _progress_lines,
)
from di_effect_cli.control_plane.state.views.coordination.rendering_runtime.agent import (
    _sync_target_lines,
)
from di_effect_cli.control_plane.state.views.coordination.rendering_runtime.radar import (
    _coordination_radar_lines,
)
from di_effect_cli.control_plane.state.views.coordination.text import sync_target_preview
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.sequences.rendered import unique_rendered_values
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_or_empty
from di_effect_tooling.runtime.shape import mapping_sequence

# ============================================================================
# Types and Constants
# ============================================================================

_COORDINATION_PREVIEW_LIMIT = 6
_PAIR_PREVIEW_COUNT = 2

# ============================================================================
# Public API
# ============================================================================


def coordination_awareness_section(
    awareness: Dict[str, object],
    *,
    agent_id: str,
) -> dict:
    """Return one global coordination summary section."""
    summary = mapping_or_empty(awareness.get('summary'))
    rows: List[Tuple[str, object]] = [
        ('Tracked agents', int_value(summary.get('tracked_agents'), default=0)),
        ('Active agents', int_value(summary.get('active_agents'), default=0)),
        ('Agents with unread', int_value(summary.get('agents_with_unread'), default=0)),
        ('Pending handoffs', int_value(summary.get('pending_handoffs'), default=0)),
        ('Closeout gaps', int_value(summary.get('pending_closeout_gaps'), default=0)),
        (
            'Active break-glass tasks',
            int_value(summary.get('active_break_glass_tasks'), default=0),
        ),
        ('Pending conflicts', int_value(summary.get('pending_conflicts'), default=0)),
        ('Observation gaps', int_value(summary.get('pending_observation_gaps'), default=0)),
        ('Stalled gaps', int_value(summary.get('stalled_observation_gaps'), default=0)),
        ('Sync targets', int_value(summary.get('sync_targets'), default=0)),
        ('Acked actions', int_value(summary.get('acked_coordination_actions'), default=0)),
        ('Claimed actions', int_value(summary.get('claimed_coordination_actions'), default=0)),
        (
            'Reclaimable actions',
            int_value(summary.get('reclaimable_coordination_actions'), default=0),
        ),
        (
            'Escalated actions',
            int_value(summary.get('escalated_coordination_actions'), default=0),
        ),
    ]
    if agent_id:
        rows.append(('Selected agent', agent_id))
    return section_payload(
        'Coordination Awareness',
        rows=rows,
        bullets=_coordination_radar_lines(awareness, selected_agent_id=agent_id) or ['(none)'],
    )


def coordination_edges_section(
    awareness: Dict[str, object],
    *,
    title: str = 'Coordination Edges',
    agent_id: str = '',
    task_id: str = '',
) -> dict:
    """Return one global coordination-edge summary section."""
    sync_edges = _filtered_sync_edges(
        mapping_sequence(awareness.get('sync_edges')),
        agent_id=agent_id,
        task_id=task_id,
    )
    observation_gap_count = sum(
        int_value(edge.get('pending_observation_gaps'), default=0) for edge in sync_edges
    )
    bullets = [_sync_edge_line(edge) for edge in sync_edges[:_COORDINATION_PREVIEW_LIMIT]]
    if len(sync_edges) > _COORDINATION_PREVIEW_LIMIT:
        bullets.append(
            '{} more coordination edge{} omitted.'.format(
                len(sync_edges) - _COORDINATION_PREVIEW_LIMIT,
                '' if len(sync_edges) - _COORDINATION_PREVIEW_LIMIT == 1 else 's',
            )
        )
    return section_payload(
        title,
        rows=[
            ('Edges', len(sync_edges)),
            ('Observation gaps', observation_gap_count),
            (
                'Stalled gaps',
                sum(
                    int_value(edge.get('pending_observation_gaps'), default=0)
                    for edge in sync_edges
                    if str(edge.get('observation_gap_state') or '').strip() == 'stalled'
                ),
            ),
        ],
        bullets=bullets or ['(none)'],
    )


def coordination_priority_section(
    awareness: Dict[str, object],
    *,
    title: str = 'Coordination Priorities',
    agent_id: str = '',
    task_id: str = '',
) -> dict:
    """Return one prioritized coordination-action section."""
    actions = _filtered_coordination_actions(
        mapping_sequence(awareness.get('coordination_actions')),
        agent_id=agent_id,
        task_id=task_id,
    )
    bullets = [
        _coordination_action_line(action, agent_id=agent_id)
        for action in actions[:_COORDINATION_PREVIEW_LIMIT]
    ]
    if len(actions) > _COORDINATION_PREVIEW_LIMIT:
        bullets.append(
            '{} more coordination priorit{} omitted.'.format(
                len(actions) - _COORDINATION_PREVIEW_LIMIT,
                'y' if len(actions) - _COORDINATION_PREVIEW_LIMIT == 1 else 'ies',
            )
        )
    return section_payload(
        title,
        rows=[
            (
                'Blocking',
                len(
                    [
                        action
                        for action in actions
                        if str(action.get('severity') or '').strip() == 'blocking'
                    ]
                ),
            ),
            (
                'Action',
                len(
                    [
                        action
                        for action in actions
                        if str(action.get('severity') or '').strip() == 'action'
                    ]
                ),
            ),
            (
                'Notice',
                len(
                    [
                        action
                        for action in actions
                        if str(action.get('severity') or '').strip() == 'notice'
                    ]
                ),
            ),
            (
                'Acked',
                len([action for action in actions if bool(action.get('acked'))]),
            ),
            (
                'Claimed',
                len([action for action in actions if bool(action.get('claimed'))]),
            ),
            (
                'Reclaimable',
                len(
                    [
                        action
                        for action in actions
                        if coordination_action_takeover_allowed(action, agent_id='')
                    ]
                ),
            ),
            (
                'Escalated',
                len([action for action in actions if bool(action.get('escalated'))]),
            ),
        ],
        bullets=bullets or ['(none)'],
    )


def agent_coordination_section(
    agent_view: Dict[str, object],
    *,
    title: str = 'Agent Coordination',
    candidate_task_id: str = '',
) -> dict:
    """Return one normalized agent coordination section."""
    sync_targets = mapping_sequence(agent_view.get('sync_targets'))
    rows = [
        ('Agent', str(agent_view.get('agent_id') or '').strip()),
        ('Heartbeat present', bool(agent_view.get('heartbeat_present'))),
        ('Progress phase', str(agent_view.get('progress_phase') or '').strip()),
        ('Progress', str(agent_view.get('progress_summary') or '').strip()),
        ('Next step', str(agent_view.get('progress_next_step') or '').strip()),
        ('Progress blockers', preview_tokens(agent_view.get('progress_blockers'))),
        ('Owned paths', preview_tokens(agent_view.get('progress_owned_paths'))),
        ('Evidence refs', preview_tokens(agent_view.get('progress_evidence_refs'))),
        ('Progress rev', int_value(agent_view.get('progress_revision'), default=0)),
        ('Progress age (s)', int_value(agent_view.get('progress_age_seconds'), default=0)),
        ('Progress stale', bool(agent_view.get('progress_stale'))),
        ('Active tasks', preview_tokens(agent_view.get('active_task_ids'))),
        ('Coordination tasks', preview_tokens(agent_view.get('coordination_task_ids'))),
        ('Coordination subjects', preview_tokens(agent_view.get('coordination_subject_ids'))),
        ('Coordination refs', preview_tokens(agent_view.get('coordination_context_refs'))),
        ('Responsible tasks', preview_tokens(agent_view.get('responsible_task_ids'))),
        ('Unread updates', int_value(agent_view.get('unread_count'), default=0)),
        ('Handoff tasks', preview_tokens(agent_view.get('handoff_task_ids'))),
        ('Closeout gap tasks', preview_tokens(agent_view.get('closeout_gap_task_ids'))),
        ('Break-glass tasks', preview_tokens(agent_view.get('break_glass_task_ids'))),
        ('Conflict tasks', preview_tokens(agent_view.get('conflict_task_ids'))),
        ('Sync targets', sync_target_preview(sync_targets)),
        ('Observation state', str(agent_view.get('observation_state') or '').strip()),
        (
            'Observation lag (s)',
            int_value(agent_view.get('observation_lag_seconds'), default=0),
        ),
        ('Observed marker', _observed_marker(agent_view)),
        ('Heartbeat stale', bool(agent_view.get('stale'))),
    ]
    bullets = unique_rendered_values(
        _progress_lines(agent_view)
        + _observation_lines(agent_view, candidate_task_id=candidate_task_id)
        + _candidate_coordination_lines(agent_view, candidate_task_id)
        + _sync_target_lines(sync_targets)
        + _agent_inbox_lines(agent_view)
    )
    return section_payload(
        title,
        rows=rows,
        bullets=bullets[:12] or ['(none)'],
    )


def coordination_action_sections(
    *,
    rows: List[Tuple[str, object]],
    awareness: Dict[str, object],
    agent_id: str,
    task_id: str = '',
    details: Optional[List[str]] = None,
    agent_view_override: Optional[Dict[str, object]] = None,
) -> List[dict]:
    """Build one reusable action-report section list with coordination context."""
    sections = [section_payload('Summary', rows=rows)]
    if details:
        sections.append(section_payload('Details', body=details))
    agent_view = selected_agent_view(awareness, agent_id)
    if agent_view_override:
        agent_view = _merge_agent_view(agent_view, agent_view_override, agent_id=agent_id)
    if agent_view:
        sections.append(
            agent_coordination_section(
                agent_view,
                title='Coordination',
                candidate_task_id=task_id,
            )
        )
    sections.append(
        coordination_priority_section(
            awareness,
            agent_id=agent_id,
            task_id=task_id,
        )
    )
    sections.append(
        coordination_edges_section(
            awareness,
            agent_id=agent_id,
            task_id=task_id,
        )
    )
    sections.append(recent_coordination_section(awareness))
    return sections


def recent_coordination_section(
    awareness: Dict[str, object],
    *,
    title: str = 'Recent Coordination',
) -> dict:
    """Return one recent coordination event section."""
    recent_events = mapping_sequence(awareness.get('recent_events'))
    bullets = [
        '{} {}'.format(
            str(event.get('ts') or '').strip(),
            str(event.get('summary') or '').strip(),
        ).strip()
        for event in recent_events[-5:]
        if str(event.get('summary') or '').strip()
    ]
    return section_payload(title, bullets=bullets or ['(none)'])


# ============================================================================
# Private Helpers
# ============================================================================


def _sync_edge_line(edge: Dict[str, object]) -> str:
    agent_ids = list_tokens(edge.get('agent_ids'))
    direction = str(edge.get('direction') or '').strip()
    task_ids = list_tokens(edge.get('task_ids'))
    reasons = list_tokens(edge.get('reasons'))
    pending_observation_gaps = int_value(edge.get('pending_observation_gaps'), default=0)
    pending_observation_agent_ids = list_tokens(edge.get('pending_observation_agent_ids'))
    observation_gap_state = str(edge.get('observation_gap_state') or '').strip()
    if direction and direction != 'mutual':
        agents = direction.replace('->', ' -> ')
    elif len(agent_ids) >= _PAIR_PREVIEW_COUNT:
        agents = f'{agent_ids[0]} <-> {agent_ids[1]}'
    else:
        agents = ' / '.join(agent_ids) or 'unknown'
    details: List[str] = []
    if task_ids:
        details.append(f'tasks {preview_tokens(task_ids)}')
    details.extend(_scope_detail_fragments(edge))
    if reasons:
        details.append('reasons {}'.format(', '.join(reasons[:3])))
    if pending_observation_gaps:
        details.append(
            '{} unread peer update{}'.format(
                pending_observation_gaps,
                '' if pending_observation_gaps == 1 else 's',
            )
        )
    if pending_observation_agent_ids:
        details.append('pending peers {}'.format(', '.join(pending_observation_agent_ids[:3])))
    if observation_gap_state:
        details.append(f'state {observation_gap_state}')
    if not details:
        return agents
    return '{}: {}'.format(agents, '; '.join(details))


def _coordination_action_line(
    action: Dict[str, object],
    *,
    agent_id: str = '',
) -> str:
    kind = str(action.get('kind') or '').strip()
    agents = _agent_preview(action.get('agent_ids'))
    task_preview = preview_tokens(action.get('task_ids'))
    reasons_preview = preview_tokens(action.get('reasons'))
    pending_peers = preview_tokens(action.get('pending_observation_agent_ids'))
    state = str(action.get('observation_gap_state') or '').strip()
    lifecycle_fragment = _coordination_action_lifecycle_fragment(action, agent_id=agent_id)
    task_fragment = f' on tasks {task_preview}' if task_preview else ''
    scope_fragment = _scope_sentence_fragment(action)
    peer_fragment = f'; pending peers {pending_peers}' if pending_peers else ''
    reasons_fragment = f'; reasons {reasons_preview}' if reasons_preview else ''
    if kind == 'stalled-observation-gap':
        return f'Escalate stalled observation gap between {agents}{task_fragment}{scope_fragment}{peer_fragment}{lifecycle_fragment}.'
    if kind == 'handoff-observation-gap':
        return f'Close handoff observation gap between {agents}{task_fragment}{scope_fragment}{peer_fragment}{lifecycle_fragment}.'
    if kind == 'pending-observation-gap':
        return f'Prompt unread coordination sync between {agents}{task_fragment}{scope_fragment}{peer_fragment}{lifecycle_fragment}.'
    if kind == 'handoff-sync':
        return f'Prioritize handoff coordination between {agents}{task_fragment}{scope_fragment}{reasons_fragment}{lifecycle_fragment}.'
    if kind == 'dependency-sync':
        return f'Align dependency coordination between {agents}{task_fragment}{scope_fragment}{reasons_fragment}{lifecycle_fragment}.'
    if kind == 'conflict-sync':
        return f'Resolve parallel-change coordination between {agents}{task_fragment}{scope_fragment}{reasons_fragment}{lifecycle_fragment}.'
    if state:
        return f'Keep coordination active between {agents}{task_fragment}{scope_fragment}; state {state}{reasons_fragment}{lifecycle_fragment}.'
    return f'Keep shared-scope coordination active between {agents}{task_fragment}{scope_fragment}{reasons_fragment}{lifecycle_fragment}.'


def _coordination_action_lifecycle_fragment(
    action: Dict[str, object],
    *,
    agent_id: str = '',
) -> str:
    details: List[str] = []
    if bool(action.get('claimed')):
        claim_status = coordination_action_claim_status(action, agent_id=agent_id)
        claimed_by_agent_id = str(claim_status.get('claimed_by_agent_id') or '').strip()
        if claimed_by_agent_id:
            details.append(f'claimed by {claimed_by_agent_id}')
        else:
            details.append('claimed')
        claim_state_detail = str(claim_status.get('claim_state_detail') or '').strip()
        if claim_state_detail:
            details.append(claim_state_detail)
        details.extend(_coordination_takeover_details(action, agent_id=agent_id))
    details.extend(_coordination_escalation_details(action))
    if bool(action.get('acked')):
        acked_by_agent_id = str(action.get('acked_by_agent_id') or '').strip()
        if acked_by_agent_id:
            details.append(f'acked by {acked_by_agent_id}')
        else:
            details.append('acked')
    cycle = int_value(action.get('coordination_cycle'), default=0)
    if cycle > 1:
        details.append(f'cycle {cycle}')
    if not details:
        return ''
    return ' [{}]'.format('; '.join(details))


def _coordination_takeover_details(
    action: Dict[str, object],
    *,
    agent_id: str = '',
) -> List[str]:
    claim_status = coordination_action_claim_status(action, agent_id=agent_id)
    details: List[str] = []
    if bool(claim_status.get('takeover_requires_force')):
        details.append('force required')
    if bool(claim_status.get('takeover_now')):
        details.append('takeover now')
    else:
        takeover_in_seconds = int_value(claim_status.get('takeover_in_seconds'), default=0)
        if takeover_in_seconds > 0:
            details.append(f'takeover in {takeover_in_seconds}s')
    takeover_overdue_seconds = int_value(
        claim_status.get('takeover_overdue_seconds'),
        default=0,
    )
    if takeover_overdue_seconds > 0:
        details.append(f'overdue {takeover_overdue_seconds}s')
    return details


def _coordination_escalation_details(action: Dict[str, object]) -> List[str]:
    details: List[str] = []
    if bool(action.get('escalated')):
        overdue_seconds = int_value(
            action.get('blocking_escalation_overdue_seconds'),
            default=0,
        )
        if overdue_seconds > 0:
            details.append(f'escalated +{overdue_seconds}s')
        else:
            details.append('escalated')
        return details
    escalation_in_seconds = int_value(
        action.get('blocking_escalation_in_seconds'),
        default=0,
    )
    if escalation_in_seconds > 0:
        details.append(f'escalates in {escalation_in_seconds}s')
    return details


def _scope_detail_fragments(payload: Dict[str, object]) -> List[str]:
    if list_tokens(payload.get('task_ids')):
        return []
    details: List[str] = []
    subject_ids = list_tokens(payload.get('subject_ids'))
    if subject_ids:
        details.append(f'subjects {preview_tokens(subject_ids)}')
    context_refs = list_tokens(payload.get('context_refs'))
    if context_refs:
        details.append(f'refs {preview_tokens(context_refs)}')
    return details


def _scope_sentence_fragment(payload: Dict[str, object]) -> str:
    details = _scope_detail_fragments(payload)
    if not details:
        return ''
    return '; {}'.format('; '.join(details))


def _filtered_sync_edges(
    sync_edges: List[Dict[str, object]],
    *,
    agent_id: str,
    task_id: str,
) -> List[Dict[str, object]]:
    agent_token = str(agent_id or '').strip()
    task_token = str(task_id or '').strip()
    filtered: List[Dict[str, object]] = []
    for edge in sync_edges:
        agent_ids = list_tokens(edge.get('agent_ids'))
        if agent_token and agent_token not in agent_ids:
            continue
        filtered.append(edge)
    if not task_token:
        return filtered
    task_filtered: List[Dict[str, object]] = []
    for edge in filtered:
        task_ids = list_tokens(edge.get('task_ids'))
        if task_token in task_ids:
            task_filtered.append(edge)
    return task_filtered or filtered


def _filtered_coordination_actions(
    actions: List[Dict[str, object]],
    *,
    agent_id: str,
    task_id: str,
) -> List[Dict[str, object]]:
    agent_token = str(agent_id or '').strip()
    task_token = str(task_id or '').strip()
    filtered: List[Dict[str, object]] = []
    for action in actions:
        agent_ids = list_tokens(action.get('agent_ids'))
        if agent_token and agent_token not in agent_ids:
            continue
        filtered.append(action)
    if not task_token:
        return filtered
    task_filtered: List[Dict[str, object]] = []
    for action in filtered:
        task_ids = list_tokens(action.get('task_ids'))
        if task_token in task_ids:
            task_filtered.append(action)
    return task_filtered or filtered


def _agent_preview(values: object) -> str:
    tokens = list_tokens(values)
    if not tokens:
        return 'tracked peers'
    preview = (
        ' <-> '.join(tokens[:_PAIR_PREVIEW_COUNT])
        if len(tokens) >= _PAIR_PREVIEW_COUNT
        else tokens[0]
    )
    if len(tokens) > _PAIR_PREVIEW_COUNT:
        preview = f'{preview}, +{len(tokens) - _PAIR_PREVIEW_COUNT} more'
    return preview
