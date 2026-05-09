"""Board coordination rendering helpers.

Responsibility: Render coordination-specific board sections and heartbeat coordination metadata.
Usage: Import from board rendering when building coordination radar, edges, and priorities.
Boundary: Pure presentation only; no snapshot reads, file writes, or event mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_cli.control_plane.core.text import preview_text
from di_effect_cli.control_plane.core.text import preview_tokens
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    coordination_action_claim_status,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.observation import (
    observation_followup_command,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.views import (
    normalized_agent_views,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.views import selected_agent_view
from di_effect_cli.control_plane.state.views.coordination.text import sync_target_preview
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_tooling.runtime.shape import int_value
from di_effect_tooling.runtime.shape import mapping_sequence
from di_effect_tooling.runtime.shape import string_sequence

# ============================================================================
# Public API
# ============================================================================


def render_coordination_radar(awareness: Dict[str, object]) -> List[str]:
    """Return board-ready coordination radar lines."""
    agent_views = normalized_agent_views(awareness)
    if not agent_views:
        return ['- (empty)']
    lines: List[str] = []
    for agent_id in sorted(agent_views):
        lines.extend(
            _coordination_radar_agent_lines(
                str(agent_id or '').strip(),
                dict(agent_views.get(agent_id) or {}),
            )
        )
    return lines


def render_recent_coordination_events(awareness: Dict[str, object]) -> List[str]:
    """Return board-ready recent coordination event lines."""
    recent_events = mapping_sequence(awareness.get('recent_events'))
    if not recent_events:
        return ['- (empty)']
    lines: List[str] = []
    for event in recent_events[-5:]:
        ts = str(event.get('ts') or '').strip()
        summary = str(event.get('summary') or '').strip()
        if summary:
            lines.append(f'- {ts} {summary}'.strip())
    return lines or ['- (empty)']


def render_coordination_edges(
    awareness: Dict[str, object],
    *,
    pair_label_min_agent_count: int,
    preview_limit: int,
) -> List[str]:
    """Return board-ready coordination edge lines."""
    sync_edges = mapping_sequence(awareness.get('sync_edges'))
    if not sync_edges:
        return ['- (empty)']
    lines = [
        _coordination_edge_line(edge, pair_label_min_agent_count=pair_label_min_agent_count)
        for edge in sync_edges[:preview_limit]
    ]
    if len(sync_edges) > preview_limit:
        lines.append(
            '- {} more coordination edge{} omitted.'.format(
                len(sync_edges) - preview_limit,
                '' if len(sync_edges) - preview_limit == 1 else 's',
            )
        )
    return lines


def render_coordination_priorities(
    awareness: Dict[str, object],
    *,
    pair_label_min_agent_count: int,
    preview_limit: int,
) -> List[str]:
    """Return board-ready coordination priority lines."""
    actions = mapping_sequence(awareness.get('coordination_actions'))
    if not actions:
        return ['- (empty)']
    lines = [
        _coordination_priority_line(action, pair_label_min_agent_count=pair_label_min_agent_count)
        for action in actions[:preview_limit]
    ]
    if len(actions) > preview_limit:
        lines.append(
            '- {} more coordination priorit{} omitted.'.format(
                len(actions) - preview_limit,
                'y' if len(actions) - preview_limit == 1 else 'ies',
            )
        )
    return lines


def heartbeat_awareness_meta(
    awareness: Dict[str, object],
    agent_id: str,
) -> List[str]:
    """Return compact coordination metadata fragments for one heartbeat row."""
    agent_view = selected_agent_view(awareness, agent_id) or {}
    return _coordination_meta_fragments(agent_view)


# ============================================================================
# Private Helpers
# ============================================================================


def _coordination_radar_agent_lines(
    agent_id: str,
    agent_view: Dict[str, object],
) -> List[str]:
    """Return radar lines for one agent row."""
    summary_parts = _coordination_meta_fragments(agent_view)
    lines = [
        '- **{}**: {}'.format(
            agent_id,
            ', '.join(summary_parts or ['no active coordination items']),
        )
    ]
    lines.extend(_coordination_observation_lines(agent_view))
    lines.extend(_coordination_inbox_lines(agent_view))
    return lines


def _coordination_meta_fragments(agent_view: Dict[str, object]) -> List[str]:
    """Return compact coordination summary fragments for one agent view."""
    meta: List[str] = []
    active_task_ids = string_sequence(agent_view.get('active_task_ids'))
    coordination_task_ids = string_sequence(agent_view.get('coordination_task_ids'))
    if active_task_ids:
        meta.append(f'tasks={preview_tokens(active_task_ids, overflow="ellipsis")}')
    elif coordination_task_ids:
        meta.append(f'coordination={preview_tokens(coordination_task_ids, overflow="ellipsis")}')
    meta.extend(_progress_meta_fragments(agent_view))
    unread_count = int_value(agent_view.get('unread_count'), default=0)
    if unread_count:
        meta.append(f'unread={unread_count}')
    progress_blockers = string_sequence(agent_view.get('progress_blockers'))
    if progress_blockers:
        meta.append(f'blockers={preview_tokens(progress_blockers, overflow="ellipsis")}')
    closeout_gap_task_ids = string_sequence(agent_view.get('closeout_gap_task_ids'))
    if closeout_gap_task_ids:
        meta.append(f'closeout={preview_tokens(closeout_gap_task_ids, overflow="ellipsis")}')
    break_glass_task_ids = string_sequence(agent_view.get('break_glass_task_ids'))
    if break_glass_task_ids:
        meta.append(f'break-glass={preview_tokens(break_glass_task_ids, overflow="ellipsis")}')
    sync_targets = mapping_sequence(agent_view.get('sync_targets'))
    if sync_targets:
        meta.append(f'sync={sync_target_preview(sync_targets, limit=2, overflow="ellipsis")}')
    return meta


def _progress_meta_fragments(agent_view: Dict[str, object]) -> List[str]:
    """Return compact progress-specific summary fragments for one agent view."""
    meta: List[str] = []
    progress_summary = preview_text(agent_view.get('progress_summary'), limit=56)
    if progress_summary:
        meta.append(f'progress={progress_summary}')
    else:
        progress_phase = str(agent_view.get('progress_phase') or '').strip()
        if progress_phase:
            meta.append(f'phase={progress_phase}')
    if bool(agent_view.get('progress_stale')):
        progress_age_seconds = int_value(agent_view.get('progress_age_seconds'), default=0)
        if progress_age_seconds > 0:
            meta.append(f'progress-stale={progress_age_seconds}s')
        else:
            meta.append('progress-stale')
    return meta


def _coordination_observation_lines(agent_view: Dict[str, object]) -> List[str]:
    """Return observation summary and follow-up lines for one agent view."""
    lines: List[str] = []
    observation_summary = str(agent_view.get('observation_summary') or '').strip()
    if observation_summary:
        lines.append(f'  - observation: {observation_summary}')
    followup_command = observation_followup_command(agent_view)
    if followup_command:
        lines.append(f'  - observe: {followup_command}')
    return lines


def _coordination_inbox_lines(agent_view: Dict[str, object]) -> List[str]:
    """Return inbox lines for one agent view."""
    lines: List[str] = []
    for item in mapping_sequence(agent_view.get('inbox'))[:3]:
        severity = str(item.get('severity') or 'info').strip()
        summary = str(item.get('summary') or '').strip()
        if summary:
            lines.append(f'  - [{severity}] {summary}')
    return lines


def _coordination_edge_line(
    edge: Dict[str, object],
    *,
    pair_label_min_agent_count: int,
) -> str:
    """Return one rendered coordination edge line."""
    label = _coordination_pair_label(
        agents=_payload_tokens(edge, 'agent_ids'),
        direction=str(edge.get('direction') or '').strip(),
        pair_label_min_agent_count=pair_label_min_agent_count,
    )
    details = _coordination_edge_detail_fragments(edge)
    line = f'- {label}'
    if details:
        line += ' ({})'.format('; '.join(details))
    return line


def _coordination_edge_detail_fragments(edge: Dict[str, object]) -> List[str]:
    """Return rendered detail fragments for one coordination edge."""
    details: List[str] = []
    task_ids = _payload_tokens(edge, 'task_ids')
    reasons = _payload_tokens(edge, 'reasons')
    pending_observation_agent_ids = _payload_tokens(edge, 'pending_observation_agent_ids')
    if task_ids:
        details.append(f'tasks={preview_tokens(task_ids, overflow="ellipsis")}')
    details.extend(_taskless_scope_detail_fragments(edge))
    if reasons:
        details.append('reasons={}'.format('/'.join(reasons[:3])))
    pending_observation_gaps = int_value(edge.get('pending_observation_gaps'), default=0)
    if pending_observation_gaps:
        details.append(f'gaps={pending_observation_gaps}')
    if pending_observation_agent_ids:
        details.append('pending={}'.format(','.join(pending_observation_agent_ids[:3])))
    observation_gap_state = str(edge.get('observation_gap_state') or '').strip()
    if observation_gap_state:
        details.append(f'state={observation_gap_state}')
    return details


def _coordination_priority_line(
    action: Dict[str, object],
    *,
    pair_label_min_agent_count: int,
) -> str:
    """Return one rendered coordination priority line."""
    label = _coordination_pair_label(
        agents=_payload_tokens(action, 'agent_ids'),
        direction='',
        pair_label_min_agent_count=pair_label_min_agent_count,
    )
    details = _coordination_priority_detail_fragments(action)
    return '- {} ({})'.format(label, '; '.join(details))


def _coordination_priority_detail_fragments(action: Dict[str, object]) -> List[str]:
    """Return rendered detail fragments for one coordination priority."""
    details: List[str] = []
    severity = str(action.get('severity') or '').strip()
    kind = str(action.get('kind') or '').strip()
    task_ids = _payload_tokens(action, 'task_ids')
    pending_agents = _payload_tokens(action, 'pending_observation_agent_ids')
    if severity:
        details.append(f'severity={severity}')
    if kind:
        details.append(f'kind={kind}')
    if task_ids:
        details.append(f'tasks={preview_tokens(task_ids, overflow="ellipsis")}')
    details.extend(_taskless_scope_detail_fragments(action))
    if pending_agents:
        details.append('pending={}'.format(','.join(pending_agents[:3])))
    if bool(action.get('acked')):
        acked_by_agent_id = str(action.get('acked_by_agent_id') or '').strip() or 'unknown'
        details.append(f'acked={acked_by_agent_id}')
    if bool(action.get('claimed')):
        claimed_by_agent_id = str(action.get('claimed_by_agent_id') or '').strip() or 'unknown'
        details.append(f'claimed={claimed_by_agent_id}')
    claim_state = str(action.get('claim_state') or '').strip()
    if claim_state and claim_state != 'active':
        details.append(f'claim-state={claim_state}')
    details.extend(_claim_takeover_detail_fragments(action))
    if bool(action.get('escalated')):
        details.append('escalated=yes')
    details.extend(_blocking_escalation_detail_fragments(action))
    cycle = int_value(action.get('coordination_cycle'), default=0)
    if cycle > 1:
        details.append(f'cycle={cycle}')
    return details


def _coordination_pair_label(
    *,
    agents: List[str],
    direction: str,
    pair_label_min_agent_count: int,
) -> str:
    """Return a rendered pair label for one coordination edge or action."""
    if direction and direction != 'mutual':
        return direction.replace('->', ' -> ')
    if len(agents) >= pair_label_min_agent_count:
        return f'{agents[0]} <-> {agents[1]}'
    return ' / '.join(agents) or 'unknown'


def _payload_tokens(payload: Dict[str, object], key: str) -> List[str]:
    """Return normalized tokens for one list-valued payload field."""
    return list_tokens(payload.get(key))


def _taskless_scope_detail_fragments(payload: Dict[str, object]) -> List[str]:
    if [item for item in string_sequence(payload.get('task_ids')) if item.strip()]:
        return []
    details: List[str] = []
    subject_ids = [item for item in string_sequence(payload.get('subject_ids')) if item.strip()]
    if subject_ids:
        details.append(f'subjects={preview_tokens(subject_ids, overflow="ellipsis")}')
    context_refs = [item for item in string_sequence(payload.get('context_refs')) if item.strip()]
    if context_refs:
        details.append(f'refs={preview_tokens(context_refs, overflow="ellipsis")}')
    return details


def _claim_takeover_detail_fragments(action: Dict[str, object]) -> List[str]:
    claim_status = coordination_action_claim_status(action, agent_id='')
    details: List[str] = []
    if bool(claim_status.get('takeover_requires_force')):
        details.append('force-required')
    if bool(claim_status.get('takeover_now')):
        details.append('takeover=now')
    else:
        takeover_in_seconds = int_value(claim_status.get('takeover_in_seconds'), default=0)
        if takeover_in_seconds > 0:
            details.append(f'takeover-in={takeover_in_seconds}s')
    takeover_overdue_seconds = int_value(claim_status.get('takeover_overdue_seconds'), default=0)
    if takeover_overdue_seconds > 0:
        details.append(f'takeover-overdue={takeover_overdue_seconds}s')
    return details


def _blocking_escalation_detail_fragments(action: Dict[str, object]) -> List[str]:
    details: List[str] = []
    if bool(action.get('escalated')):
        overdue_seconds = int_value(action.get('blocking_escalation_overdue_seconds'), default=0)
        if overdue_seconds > 0:
            details.append(f'escalated-overdue={overdue_seconds}s')
        return details
    escalation_in_seconds = int_value(action.get('blocking_escalation_in_seconds'), default=0)
    if escalation_in_seconds > 0:
        details.append(f'escalates-in={escalation_in_seconds}s')
    return details
