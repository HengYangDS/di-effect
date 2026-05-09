"""Agent coordination awareness view projection.

Responsibility: Normalize agent coordination awareness into stable agent-view payloads.
Usage: Import from command and rendering modules that need selected-agent or filtered awareness views.
Boundary: Pure projection only; observation follow-up command construction lives in `observation`.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional
from typing import Tuple

from di_effect_cli.control_plane.core.text import preview_text
from di_effect_cli.control_plane.core.time import parse_ts
from di_effect_cli.control_plane.state.analysis.awareness.primitives import (
    AGENT_PROGRESS_STALE_SECONDS,
)
from di_effect_cli.control_plane.state.views.coordination.awareness.observation import (
    observation_followup_command,
)
from di_effect_core.normalize.projection.execution import project_mapping
from di_effect_core.normalize.projection.mapping import mapping_list
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.projection.model import projection_field
from di_effect_core.normalize.projection.model import projection_fields
from di_effect_core.normalize.tokens.numbers import non_negative_int_token
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.text import collapsed_text_token
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Types and Constants
# ============================================================================

_SYNC_REASON_ORDER = {
    'handoff': 0,
    'dependency': 1,
    'dependent': 2,
    'overlap': 3,
    'shared-file': 4,
    'checkout': 5,
    'context': 6,
    'subject': 7,
    'note': 8,
}
_AGENT_SCOPE_FIELDS = projection_fields(
    (
        'active_task_ids',
        'coordination_task_ids',
        'active_subject_ids',
        'active_context_refs',
        'coordination_subject_ids',
        'coordination_context_refs',
        'responsible_task_ids',
        'related_task_ids',
    ),
    normalizer=list_tokens,
    default=(),
)
_AGENT_PROGRESS_FIELDS = (
    *projection_fields(
        ('progress_phase', 'progress_summary', 'progress_next_step', 'last_progress_ts'),
        normalizer=text_token,
        default='',
    ),
    *projection_fields(
        ('progress_blockers', 'progress_owned_paths', 'progress_evidence_refs'),
        normalizer=list_tokens,
        default=(),
    ),
    projection_field('progress_revision', normalizer=non_negative_int_token, default=0),
    projection_field('progress_age_seconds', normalizer=non_negative_int_token, default=0),
)
_AGENT_DIRECTIVE_FIELDS = (
    projection_field('directive_id', normalizer=text_token, default=''),
    projection_field('directive_revision', normalizer=non_negative_int_token, default=0),
)
_AGENT_TASK_STATE_FIELDS = (
    *projection_fields(
        (
            'conflict_task_ids',
            'handoff_task_ids',
            'closeout_gap_task_ids',
            'break_glass_task_ids',
            'tail_close_task_ids',
        ),
        normalizer=list_tokens,
        default=(),
    ),
    projection_field(
        'break_glass_overrides',
        normalizer=lambda value: _normalized_break_glass_overrides(mapping_list(value)),
        default=(),
    ),
    projection_field(
        'tail_close_plans',
        normalizer=lambda value: _normalized_tail_close_plans(mapping_list(value)),
        default=(),
    ),
)
_BREAK_GLASS_OVERRIDE_FIELDS = (
    projection_field('task_id', normalizer=text_token, default='', omit_empty=True),
    projection_field('agent_id', normalizer=text_token, default='', omit_empty=True),
    projection_field('reasons', normalizer=list_tokens, default=(), omit_empty=True),
    projection_field('force_note', normalizer=collapsed_text_token, default='', omit_empty=True),
)
_TAIL_CLOSE_PLAN_FIELDS = (
    projection_field('task_id', normalizer=text_token, default='', omit_empty=True),
    projection_field('state', normalizer=text_token, default='', omit_empty=True),
    projection_field('label', normalizer=collapsed_text_token, default='', omit_empty=True),
    projection_field('next_action', normalizer=collapsed_text_token, default='', omit_empty=True),
    projection_field('closeout_gap_fields', normalizer=list_tokens, default=(), omit_empty=True),
    projection_field('proof_commands', normalizer=list_tokens, default=(), omit_empty=True),
    projection_field('closeout_commands', normalizer=list_tokens, default=(), omit_empty=True),
    projection_field(
        'break_glass_note',
        normalizer=collapsed_text_token,
        default='',
        omit_empty=True,
    ),
)
_PEER_SYNC_TARGET_FIELDS = (
    projection_field(
        'peer_active_task_ids',
        source='active_task_ids',
        normalizer=list_tokens,
        default=(),
        omit_empty=True,
    ),
    projection_field(
        'peer_coordination_task_ids',
        source='coordination_task_ids',
        normalizer=list_tokens,
        default=(),
        omit_empty=True,
    ),
    projection_field(
        'peer_responsible_task_ids',
        source='responsible_task_ids',
        normalizer=list_tokens,
        default=(),
        omit_empty=True,
    ),
    projection_field(
        'peer_progress_phase',
        source='progress_phase',
        normalizer=text_token,
        default='',
        omit_empty=True,
    ),
    projection_field(
        'peer_progress_summary',
        source='progress_summary',
        normalizer=preview_text,
        default='',
        omit_empty=True,
    ),
    projection_field(
        'peer_progress_next_step',
        source='progress_next_step',
        normalizer=preview_text,
        default='',
        omit_empty=True,
    ),
    projection_field(
        'peer_progress_blockers',
        source='progress_blockers',
        normalizer=list_tokens,
        default=(),
        omit_empty=True,
    ),
    projection_field(
        'peer_progress_owned_paths',
        source='progress_owned_paths',
        normalizer=list_tokens,
        default=(),
        omit_empty=True,
    ),
    projection_field(
        'peer_progress_revision',
        source='progress_revision',
        normalizer=non_negative_int_token,
        default=0,
        omit_empty=True,
    ),
    projection_field(
        'peer_progress_age_seconds',
        source='progress_age_seconds',
        normalizer=non_negative_int_token,
        default=0,
        omit_empty=True,
    ),
)

# ============================================================================
# Public API
# ============================================================================


def selected_agent_view(
    awareness: Dict[str, object],
    agent_id: str,
) -> Optional[Dict[str, object]]:
    """Return one normalized agent coordination view from awareness state."""
    token = text_token(agent_id)
    if not token:
        return None
    return normalized_agent_views(awareness).get(token)


def selected_agent_observation_warning(
    awareness: Dict[str, object],
    agent_id: str,
) -> str:
    """Return one selected-agent observation warning when coordination is stale."""
    token = text_token(agent_id)
    if not token:
        return ''
    summary = text_token((selected_agent_view(awareness, token) or {}).get('observation_summary'))
    if not summary:
        return ''
    return f'Selected agent {token}: {summary}'


def filtered_awareness_summary(
    summary: object,
    *,
    agent_views: List[Dict[str, object]],
) -> Dict[str, object]:
    """Return one awareness summary recomputed from the selected agent view set."""
    payload = mapping_payload(summary)
    payload['tracked_agents'] = len(agent_views)
    payload['active_agents'] = len(
        [
            agent_view
            for agent_view in agent_views
            if bool(agent_view.get('heartbeat_present')) and not bool(agent_view.get('stale'))
        ]
    )
    payload['agents_with_progress'] = len(
        [agent_view for agent_view in agent_views if bool(agent_view.get('progress_present'))]
    )
    payload['agents_with_stale_progress'] = len(
        [agent_view for agent_view in agent_views if bool(agent_view.get('progress_stale'))]
    )
    payload['agents_with_unread'] = len(
        [
            agent_view
            for agent_view in agent_views
            if non_negative_int_token(agent_view.get('unread_count')) > 0
        ]
    )
    return payload


def filtered_awareness_payload(
    awareness: Dict[str, object],
    *,
    agent_id: str,
) -> Dict[str, object]:
    """Return one normalized awareness payload scoped to the selected agent when present."""
    agent_view, agent_views = _filtered_awareness_agent_views(awareness, agent_id=agent_id)
    return {
        'summary': filtered_awareness_summary(awareness.get('summary'), agent_views=agent_views),
        'warnings': list_tokens(awareness.get('warnings')),
        'recent_events': mapping_list(awareness.get('recent_events')),
        'sync_edges': mapping_list(awareness.get('sync_edges')),
        'coordination_actions': mapping_list(awareness.get('coordination_actions')),
        'agents': agent_views,
        'agent_view': agent_view,
    }


def gated_awareness_payload(
    awareness: Dict[str, object],
    *,
    agent_id: str,
    agent_view: object,
) -> Dict[str, object]:
    """Return one filtered awareness payload with one authoritative selected agent view."""
    payload = filtered_awareness_payload(awareness, agent_id=agent_id)
    selected_view = mapping_payload(agent_view)
    if not selected_view:
        return payload
    payload = dict(payload)
    payload['summary'] = filtered_awareness_summary(
        payload.get('summary'),
        agent_views=[selected_view],
    )
    payload['agents'] = [selected_view]
    payload['agent_view'] = selected_view
    return payload


def normalized_agent_views(awareness: Dict[str, object]) -> Dict[str, Dict[str, object]]:
    """Return one canonical normalized agent-view map keyed by agent id."""
    raw_agents = awareness.get('agents')
    rows = (
        [(text_token(agent_id), raw_agents.get(agent_id)) for agent_id in sorted(raw_agents)]
        if isinstance(raw_agents, dict)
        else [(_agent_view_token(item), item) for item in mapping_list(raw_agents)]
        if isinstance(raw_agents, list)
        else []
    )
    base_views: Dict[str, Dict[str, object]] = {}
    for agent_id, raw_agent_view in rows:
        if not agent_id:
            continue
        agent_view = mapping_payload(raw_agent_view)
        base_views[agent_id] = _agent_base_view(agent_id, agent_view)
    return {
        agent_id: _finalized_agent_view(base_view, agent_views=base_views)
        for agent_id, base_view in base_views.items()
    }


def awareness_with_agent_view(
    awareness: Dict[str, object],
    *,
    agent_id: str,
    agent_view: Dict[str, object],
) -> Dict[str, object]:
    """Return awareness rewritten with one authoritative agent view."""
    payload = mapping_payload(awareness)
    token = text_token(agent_id)
    selected_view = mapping_payload(agent_view)
    if not token or not selected_view:
        return payload
    result = dict(payload)
    agent_views = normalized_agent_views(result)
    agent_views[token] = selected_view
    result['agents'] = agent_views
    result['summary'] = filtered_awareness_summary(
        result.get('summary'),
        agent_views=list(agent_views.values()),
    )
    return result


# ============================================================================
# Private Helpers
# ============================================================================


def _agent_base_view(agent_id: str, raw_view: Dict[str, object]) -> Dict[str, object]:
    heartbeat_present = bool(raw_view.get('heartbeat_present'))
    stale = bool(raw_view.get('stale'))
    observed_ts = text_token(raw_view.get('observed_ts'))
    unread_count = non_negative_int_token(raw_view.get('unread_count'))
    inbox = mapping_list(raw_view.get('inbox'))
    latest_unread_ts = _latest_item_ts(inbox)
    observation_state = _observation_state(
        heartbeat_present=heartbeat_present,
        stale=stale,
        unread_count=unread_count,
    )
    observation_lag_seconds = _elapsed_seconds(observed_ts, latest_unread_ts)
    return {
        'agent_id': agent_id,
        'heartbeat_present': heartbeat_present,
        **_normalized_agent_scope_fields(raw_view),
        **_normalized_agent_progress_fields(raw_view, stale=stale),
        **project_mapping(raw_view, _AGENT_DIRECTIVE_FIELDS),
        'observed_event_id': text_token(raw_view.get('observed_event_id')),
        'observed_ts': observed_ts,
        'stale': stale,
        'unread_count': unread_count,
        'latest_unread_ts': latest_unread_ts,
        'observation_state': observation_state,
        'observation_lag_seconds': observation_lag_seconds,
        'observation_summary': _observation_summary(
            observation_state=observation_state,
            unread_count=unread_count,
            observation_lag_seconds=observation_lag_seconds,
        ),
        **_normalized_agent_task_state_fields(raw_view),
        'sync_targets': mapping_list(raw_view.get('sync_targets')),
        'inbox': inbox,
    }


def _normalized_agent_scope_fields(raw_view: Dict[str, object]) -> Dict[str, object]:
    return project_mapping(raw_view, _AGENT_SCOPE_FIELDS)


def _normalized_agent_progress_fields(
    raw_view: Dict[str, object],
    *,
    stale: bool,
) -> Dict[str, object]:
    payload = project_mapping(raw_view, _AGENT_PROGRESS_FIELDS)
    progress_age_seconds = non_negative_int_token(payload.get('progress_age_seconds'))
    payload['progress_present'] = bool(
        raw_view.get('progress_present')
        or payload['progress_phase']
        or payload['progress_summary']
        or payload['progress_next_step']
        or payload['progress_blockers']
        or payload['progress_owned_paths']
        or payload['progress_evidence_refs']
        or payload['progress_revision']
        or payload['last_progress_ts']
    )
    payload['progress_stale'] = bool(raw_view.get('progress_stale')) or (
        bool(payload['progress_present'])
        and not stale
        and progress_age_seconds > AGENT_PROGRESS_STALE_SECONDS
    )
    return payload


def _normalized_agent_task_state_fields(raw_view: Dict[str, object]) -> Dict[str, object]:
    return project_mapping(raw_view, _AGENT_TASK_STATE_FIELDS)


def _finalized_agent_view(
    base_view: Dict[str, object],
    *,
    agent_views: Dict[str, Dict[str, object]],
) -> Dict[str, object]:
    view = dict(base_view)
    view['sync_targets'] = _enriched_sync_targets(
        mapping_list(base_view.get('sync_targets')),
        agent_views=agent_views,
    )
    view['observation_followup_command'] = observation_followup_command(view)
    return view


def _filtered_awareness_agent_views(
    awareness: Dict[str, object],
    *,
    agent_id: str,
) -> Tuple[Optional[Dict[str, object]], List[Dict[str, object]]]:
    agent_views = normalized_agent_views(awareness)
    agent_view = agent_views.get(text_token(agent_id)) if agent_id else None
    if agent_view is not None:
        return agent_view, [agent_view]
    return agent_view, list(agent_views.values())


def _agent_view_token(value: object) -> str:
    payload = mapping_payload(value)
    return text_token(payload.get('agent_id'))


def _enriched_sync_targets(
    sync_targets: List[Dict[str, object]],
    *,
    agent_views: Dict[str, Dict[str, object]],
) -> List[Dict[str, object]]:
    enriched: List[Dict[str, object]] = []
    for raw_target in sync_targets:
        target = _normalized_sync_target(raw_target)
        agent_id = text_token(target.get('agent_id'))
        peer_view = mapping_payload(agent_views.get(agent_id))
        target.update(_peer_sync_target_projection(peer_view))
        enriched.append(target)
    enriched.sort(key=_sync_target_sort_key)
    return enriched


def _normalized_sync_target(raw_target: Dict[str, object]) -> Dict[str, object]:
    target = dict(raw_target)
    target['agent_id'] = text_token(target.get('agent_id'))
    target['task_ids'] = list_tokens(target.get('task_ids'))
    target['reasons'] = list_tokens(target.get('reasons'))
    for key in ('subject_ids', 'context_refs', 'peer_unread_task_ids', 'peer_unread_event_ids'):
        if key in target:
            target[key] = list_tokens(target.get(key))
    peer_unread_count = non_negative_int_token(target.get('peer_unread_count'))
    target.pop('peer_unread', None)
    if peer_unread_count:
        target['peer_unread_count'] = peer_unread_count
        target['peer_unread'] = True
    else:
        target.pop('peer_unread_count', None)
    return target


def _peer_sync_target_projection(peer_view: Dict[str, object]) -> Dict[str, object]:
    projection = project_mapping(peer_view, _PEER_SYNC_TARGET_FIELDS, omit_empty=True)
    for source_key, target_key in (
        ('progress_stale', 'peer_progress_stale'),
        ('stale', 'peer_stale'),
    ):
        if bool(peer_view.get(source_key)):
            projection[target_key] = True
    return projection


def _sync_target_sort_key(target: Dict[str, object]) -> tuple:
    reasons = list_tokens(target.get('reasons'))
    best_reason_rank = min((_SYNC_REASON_ORDER.get(reason, 99) for reason in reasons), default=99)
    peer_active_task_ids = list_tokens(target.get('peer_active_task_ids'))
    peer_coordination_task_ids = list_tokens(target.get('peer_coordination_task_ids'))
    peer_responsible_task_ids = list_tokens(target.get('peer_responsible_task_ids'))
    task_ids = list_tokens(target.get('task_ids'))
    return (
        best_reason_rank,
        0 if non_negative_int_token(target.get('peer_unread_count')) > 0 else 1,
        0 if peer_active_task_ids else 1,
        0 if not bool(target.get('peer_stale')) else 1,
        0 if peer_coordination_task_ids else 1,
        0 if peer_responsible_task_ids else 1,
        -len(task_ids),
        text_token(target.get('agent_id')),
    )


def _observation_state(
    *,
    heartbeat_present: bool,
    stale: bool,
    unread_count: int,
) -> str:
    if not heartbeat_present:
        return 'missing-heartbeat'
    if stale:
        return 'stale-heartbeat'
    if unread_count > 0:
        return 'lagging'
    return 'current'


def _latest_item_ts(items: List[Dict[str, object]]) -> str:
    latest_ts = ''
    for item in items:
        item_ts = text_token(item.get('ts'))
        if item_ts and (not latest_ts or item_ts > latest_ts):
            latest_ts = item_ts
    return latest_ts


def _elapsed_seconds(start_ts: str, end_ts: str) -> int:
    start = parse_ts(start_ts)
    end = parse_ts(end_ts)
    if start is None or end is None:
        return 0
    return max(0, int((end - start).total_seconds()))


def _observation_summary(
    *,
    observation_state: str,
    unread_count: int,
    observation_lag_seconds: int,
) -> str:
    if observation_state == 'missing-heartbeat':
        return 'missing heartbeat; this agent may be operating on stale memory'
    if observation_state == 'stale-heartbeat':
        return 'heartbeat stale; repo coordination state may have drifted'
    if observation_state == 'lagging':
        if observation_lag_seconds > 0:
            return 'lagging by {}s with {} unread coordination update{}'.format(
                observation_lag_seconds,
                unread_count,
                '' if unread_count == 1 else 's',
            )
        return 'lagging with {} unread coordination update{}'.format(
            unread_count,
            '' if unread_count == 1 else 's',
        )
    return ''


def _normalized_break_glass_overrides(values: List[Dict[str, object]]) -> List[Dict[str, object]]:
    normalized: List[Dict[str, object]] = []
    seen = set()
    for raw_value in values:
        payload = project_mapping(raw_value, _BREAK_GLASS_OVERRIDE_FIELDS, omit_empty=True)
        task_id = text_token(payload.get('task_id'))
        agent_id = text_token(payload.get('agent_id'))
        reasons = list_tokens(payload.get('reasons'))
        force_note = collapsed_text_token(payload.get('force_note'))
        if not task_id and not reasons and not force_note:
            continue
        key = (task_id, agent_id, tuple(reasons), force_note)
        if key in seen:
            continue
        normalized.append(payload)
        seen.add(key)
    return normalized


def _normalized_tail_close_plans(values: List[Dict[str, object]]) -> List[Dict[str, object]]:
    normalized: List[Dict[str, object]] = []
    seen = set()
    for raw_value in values:
        key, payload = _normalized_tail_close_plan(raw_value)
        if not key:
            continue
        if key in seen:
            continue
        normalized.append(payload)
        seen.add(key)
    return normalized


def _normalized_tail_close_plan(
    raw_value: Dict[str, object],
) -> Tuple[Tuple[object, ...], Dict[str, object]]:
    payload = project_mapping(raw_value, _TAIL_CLOSE_PLAN_FIELDS, omit_empty=True)
    task_id = text_token(payload.get('task_id'))
    state = text_token(payload.get('state'))
    label = collapsed_text_token(payload.get('label'))
    next_action = collapsed_text_token(payload.get('next_action'))
    break_glass_note = collapsed_text_token(payload.get('break_glass_note'))
    closeout_gap_fields = list_tokens(payload.get('closeout_gap_fields'))
    proof_commands = list_tokens(payload.get('proof_commands'))
    closeout_commands = list_tokens(payload.get('closeout_commands'))
    if not task_id and not state and not label:
        return (), {}
    return (
        (
            task_id,
            state,
            label,
            next_action,
            tuple(closeout_gap_fields),
            tuple(proof_commands),
            tuple(closeout_commands),
            break_glass_note,
        ),
        payload,
    )
