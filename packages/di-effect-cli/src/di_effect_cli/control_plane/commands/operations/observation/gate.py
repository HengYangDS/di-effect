"""Observation-gate state policy helpers.

Responsibility: decide freshness blocking state and awareness projection for observation gates.
Usage: imported by observation command surfaces before mutation or decision actions.
Boundary: pure state selection; remediation text and commands live in `remediation`.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict

from di_effect_cli.control_plane.state.views.coordination.awareness.views import (
    awareness_with_agent_view,
)

# ============================================================================
# Types and Constants
# ============================================================================

DEFAULT_AWARENESS_SURFACE = 'report'
_AWARENESS_SURFACE_POLICIES: Dict[str, Dict[str, object]] = {
    DEFAULT_AWARENESS_SURFACE: {
        'require_current_heartbeat': True,
        'projected_only_when_current': True,
    },
    'selection': {
        'require_current_heartbeat': False,
        'projected_only_when_current': False,
    },
}

# ============================================================================
# Public API
# ============================================================================


def observation_state_token(agent_view: Dict[str, object]) -> str:
    """Return the normalized observation-state token from an agent view."""
    return str(agent_view.get('observation_state') or '').strip()


def observation_gate_blocking_state(
    base_agent_view: Dict[str, object],
    projected_agent_view: Dict[str, object],
    *,
    base_agent_known: bool,
    require_current_heartbeat: bool,
) -> str:
    """Return the first freshness state that must block the requested action."""
    base_state = observation_state_token(base_agent_view)
    if require_current_heartbeat and base_state in ('missing-heartbeat', 'stale-heartbeat'):
        return base_state
    if require_current_heartbeat and not base_agent_known and projected_agent_view:
        return 'missing-heartbeat'
    projected_state = observation_state_token(projected_agent_view)
    if projected_state == 'lagging':
        return projected_state
    if bool(projected_agent_view.get('progress_stale')):
        return 'stale-progress'
    return ''


def effective_observation_gate_view(
    base_agent_view: Dict[str, object],
    projected_agent_view: Dict[str, object],
    *,
    agent_id: str,
    base_agent_known: bool,
    require_current_heartbeat: bool,
) -> Dict[str, object]:
    """Return the agent view that explains the gate decision."""
    if require_current_heartbeat and not base_agent_known:
        return _synthetic_missing_heartbeat_view(
            projected_agent_view,
            agent_id=agent_id,
        )
    base_state = observation_state_token(base_agent_view)
    if base_state in ('missing-heartbeat', 'stale-heartbeat'):
        return dict(base_agent_view)
    return dict(projected_agent_view) if projected_agent_view else dict(base_agent_view)


def effective_observation_gate_awareness(
    base_awareness: Dict[str, object],
    projected_awareness: Dict[str, object],
    *,
    agent_id: str,
    agent_view: Dict[str, object],
    blocking_state: str,
    require_current_heartbeat: bool,
) -> Dict[str, object]:
    """Return the awareness payload aligned with the selected gate view."""
    source_awareness = projected_awareness
    if require_current_heartbeat and blocking_state in ('missing-heartbeat', 'stale-heartbeat'):
        source_awareness = base_awareness
    return awareness_with_agent_view(
        source_awareness,
        agent_id=agent_id,
        agent_view=agent_view,
    )


def awareness_surface_policy(surface: str) -> Dict[str, object]:
    """Return the projection policy for one awareness surface."""
    token = str(surface or '').strip() or DEFAULT_AWARENESS_SURFACE
    policy = _AWARENESS_SURFACE_POLICIES.get(token)
    if isinstance(policy, dict):
        return policy
    message = f'Unsupported awareness surface: {token}'
    raise ValueError(message)


# ============================================================================
# Private Helpers
# ============================================================================


def _synthetic_missing_heartbeat_view(
    agent_view: Dict[str, object],
    *,
    agent_id: str,
) -> Dict[str, object]:
    payload = dict(agent_view)
    payload['agent_id'] = str(agent_id or '').strip() or str(payload.get('agent_id') or '').strip()
    payload['heartbeat_present'] = False
    payload['stale'] = False
    payload['observed_event_id'] = ''
    payload['observed_ts'] = ''
    payload['observation_state'] = 'missing-heartbeat'
    payload['observation_summary'] = (
        'missing heartbeat; this agent may be operating on stale memory'
    )
    payload['observation_followup_command'] = ''
    return payload
