"""Machine-first coordination sync-state payloads.

Responsibility: Build compact sync-state payloads and poll deltas from derived awareness.
Usage: Import from command surfaces that emit pollable machine synchronization state.
Boundary: Pure payload assembly only; rules, facts, and follow-up guidance live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import hashlib
import json
from typing import Dict
from typing import Optional

from di_effect_cli.control_plane.state.analysis.awareness.model import latest_event_marker
from di_effect_cli.control_plane.state.storage.events import control_plane_event_stream_descriptor
from di_effect_cli.control_plane.state.views.coordination.awareness.views import (
    normalized_agent_views,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.brief import (
    coordination_brief_payload,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.facts import _agent_facts
from di_effect_cli.control_plane.state.views.coordination.sync_state.facts import (
    _changed_scope_payload,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.facts import _checkout_payload
from di_effect_cli.control_plane.state.views.coordination.sync_state.facts import _peer_head_facts
from di_effect_cli.control_plane.state.views.coordination.sync_state.facts import (
    _resolved_base_awareness,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.facts import (
    _selected_agent_payload,
)
from di_effect_cli.control_plane.state.views.coordination.sync_state.guidance import (
    sync_state_guidance_payload,
)
from di_effect_core.normalize.projection.mapping import mapping_payload
from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Public API
# ============================================================================


def sync_state_payload(
    snapshot: object,
    *,
    awareness: Dict[str, object],
    base_awareness: Optional[Dict[str, object]] = None,
    agent_id: str,
) -> Dict[str, object]:
    """Return one compact machine-first sync state payload for cross-host convergence."""
    awareness = mapping_payload(awareness)
    snapshot_awareness = getattr(snapshot, 'awareness', {})
    snapshot_awareness = mapping_payload(snapshot_awareness)
    base_awareness = _resolved_base_awareness(
        awareness=awareness,
        snapshot_awareness=snapshot_awareness,
        base_awareness=base_awareness,
    )
    events = list(getattr(snapshot, 'events', []) or [])
    convergence = getattr(snapshot, 'convergence', {})
    convergence = mapping_payload(convergence)
    latest_event = latest_event_marker(events)
    checkout = _checkout_payload(convergence.get('current_checkout'))
    changed_scope = _changed_scope_payload(convergence.get('changed_scope'))
    summary = mapping_payload(awareness.get('summary'))
    agent_views = normalized_agent_views(awareness)
    base_agent_views = normalized_agent_views(base_awareness)
    agent_facts = _agent_facts(agent_views)
    base_agent_facts = _agent_facts(base_agent_views)
    selected_token = text_token(agent_id)
    selected_view = mapping_payload(agent_views.get(selected_token))
    base_selected_view = mapping_payload(base_agent_views.get(selected_token))
    selected_agent = _selected_agent_payload(selected_view)
    coordination_brief = coordination_brief_payload(awareness)
    guidance = sync_state_guidance_payload(
        convergence,
        selected_agent=selected_view,
        base_selected_agent=base_selected_view,
        base_agent_known=selected_token in base_agent_views,
    )
    latest_event_payload: Dict[str, object] = {
        'event_id': latest_event.get('event_id') or '',
        'ts': latest_event.get('ts') or '',
        'count': len(events),
    }
    payload: Dict[str, object] = {
        'token': '',
        'latest_event': latest_event_payload,
        'checkout': checkout,
        'changed_scope': changed_scope,
        'tracked_agents': int_token(summary.get('tracked_agents')),
        'active_agents': int_token(summary.get('active_agents')),
        'agents_with_progress': int_token(summary.get('agents_with_progress')),
        'agents_with_stale_progress': int_token(summary.get('agents_with_stale_progress')),
        'agents_with_unread': int_token(summary.get('agents_with_unread')),
        'agents': agent_facts,
        'selected_agent': selected_agent,
        'coordination_brief': coordination_brief,
        **guidance,
    }
    payload['event_stream'] = control_plane_event_stream_descriptor(
        latest_event=latest_event_payload
    )
    payload['token'] = _sync_token(
        latest_event=latest_event_payload,
        checkout=checkout,
        changed_scope=changed_scope,
        agents=agent_facts,
        base_agents=base_agent_facts,
        peer_heads=_peer_head_facts(convergence),
        coordination_brief=coordination_brief,
    )
    return payload


def sync_state_poll_payload(
    snapshot: object,
    *,
    awareness: Dict[str, object],
    base_awareness: Optional[Dict[str, object]] = None,
    agent_id: str,
    since_token: str = '',
) -> Dict[str, object]:
    """Return one incremental poll payload for machine-first sync-state consumers."""
    current = sync_state_payload(
        snapshot,
        awareness=awareness,
        base_awareness=base_awareness,
        agent_id=agent_id,
    )
    requested = text_token(since_token)
    if not requested:
        return {
            'since_token': '',
            'token': text_token(current.get('token')),
            'delta_state': 'initial',
            'changed': True,
            'poll_action': 'replace-cache',
            'message': 'No prior sync token supplied; capture the current sync-state payload.',
            'sync_state': current,
        }
    if requested == text_token(current.get('token')):
        return {
            'since_token': requested,
            'token': requested,
            'delta_state': 'unchanged',
            'changed': False,
            'poll_action': 'noop',
            'message': 'Sync state unchanged since the requested token.',
        }
    return {
        'since_token': requested,
        'token': text_token(current.get('token')),
        'delta_state': 'advanced',
        'changed': True,
        'poll_action': 'replace-cache',
        'message': 'Sync state advanced; replace the cached sync-state payload.',
        'sync_state': current,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _sync_token(
    *,
    latest_event: Dict[str, object],
    checkout: Dict[str, object],
    changed_scope: Dict[str, object],
    agents: object,
    base_agents: object,
    peer_heads: object,
    coordination_brief: object,
) -> str:
    source = {
        'latest_event': latest_event,
        'checkout': checkout,
        'changed_scope': changed_scope,
        'agents': agents,
        'base_agents': base_agents,
        'peer_heads': peer_heads,
        'coordination_brief': coordination_brief,
    }
    return hashlib.sha256(
        json.dumps(source, sort_keys=True, separators=(',', ':'), ensure_ascii=True).encode('utf-8')
    ).hexdigest()[:16]
