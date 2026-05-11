"""Coordination runtime claim-state helpers.

Responsibility: Project stable claim and takeover status for coordination actions.
Usage: Import from command, view, and runtime modules that reason about peer-owned claims.
Boundary: Pure claim-status logic only; no runtime persistence or event side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Any
from typing import Dict

from di_effect_cli.control_plane.state.runtime._coordination_support import (
    _RECLAIMABLE_CLAIM_STATES,
)
from di_effect_cli.control_plane.state.runtime._coordination_support import (
    _coordination_action_scope_key,
)
from di_effect_core.normalize.tokens.numbers import non_negative_int_token
from di_effect_core.normalize.tokens.sequences.lists import sorted_list_tokens

# ============================================================================
# Public API
# ============================================================================


def coordination_action_key(action: Dict[str, Any]) -> str:
    """Return one stable identity key for a coordination action."""
    scope_key = _coordination_action_scope_key(action)
    if not scope_key:
        return ''
    pending_observation_agent_ids = sorted_list_tokens(action.get('pending_observation_agent_ids'))
    if pending_observation_agent_ids:
        return '{}|pending={}'.format(scope_key, ','.join(pending_observation_agent_ids))
    return scope_key


def coordination_action_blocking_claim_owner(
    action: Dict[str, Any],
    *,
    agent_id: str,
) -> str:
    """Return the active peer claim owner that currently blocks this agent."""
    claimed_by_agent_id = str(action.get('claimed_by_agent_id') or '').strip()
    if not claimed_by_agent_id:
        return ''
    agent_token = str(agent_id or '').strip()
    if agent_token and claimed_by_agent_id == agent_token:
        return ''
    if not coordination_action_takeover_requires_force(action, agent_id=agent_token):
        return ''
    return claimed_by_agent_id


def coordination_action_claim_state_detail(claim_state: str) -> str:
    """Return one human-facing detail fragment for one claim state."""
    normalized = str(claim_state or '').strip()
    if normalized == 'stale-owner':
        return 'owner stale'
    if normalized == 'orphaned':
        return 'orphaned'
    if normalized == 'stuck-owner':
        return 'owner stuck'
    return ''


def coordination_action_claim_status(
    action: Dict[str, Any],
    *,
    agent_id: str,
) -> Dict[str, object]:
    """Return one normalized claim/takeover status projection for one action."""
    claim_state = str(action.get('claim_state') or '').strip()
    claimed_by_agent_id = str(action.get('claimed_by_agent_id') or '').strip()
    return {
        'claimed_by_agent_id': claimed_by_agent_id,
        'claim_state': claim_state,
        'claim_state_detail': coordination_action_claim_state_detail(claim_state),
        'claimed_reclaimable': _coordination_action_reclaimable_now(action),
        'takeover_allowed': coordination_action_takeover_allowed(action, agent_id=agent_id),
        'takeover_requires_force': coordination_action_takeover_requires_force(
            action,
            agent_id=agent_id,
        ),
        'takeover_now': bool(action.get('claim_takeover_now')),
        'takeover_in_seconds': non_negative_int_token(action.get('claim_takeover_in_seconds')),
        'takeover_overdue_seconds': non_negative_int_token(
            action.get('claim_takeover_overdue_seconds')
        ),
    }


def coordination_action_takeover_allowed(
    action: Dict[str, Any],
    *,
    agent_id: str,
) -> bool:
    """Return whether this agent can legitimately take over the current peer claim now."""
    claimed_by_agent_id = str(action.get('claimed_by_agent_id') or '').strip()
    if not claimed_by_agent_id:
        return False
    agent_token = str(agent_id or '').strip()
    if agent_token and claimed_by_agent_id == agent_token:
        return False
    return _coordination_action_reclaimable_now(action)


def coordination_action_takeover_requires_force(
    action: Dict[str, Any],
    *,
    agent_id: str,
) -> bool:
    """Return whether this agent would need --force to override the current peer claim."""
    claimed_by_agent_id = str(action.get('claimed_by_agent_id') or '').strip()
    if not claimed_by_agent_id:
        return False
    agent_token = str(agent_id or '').strip()
    if agent_token and claimed_by_agent_id == agent_token:
        return False
    return not _coordination_action_reclaimable_now(action)


# ============================================================================
# Private Helpers
# ============================================================================


def _coordination_action_reclaimable_now(action: Dict[str, object]) -> bool:
    """Return whether a peer-owned claim is presently reclaimable from observed facts."""
    claim_state = str(action.get('claim_state') or '').strip()
    if claim_state in _RECLAIMABLE_CLAIM_STATES:
        return True
    if bool(action.get('claim_takeover_now')):
        return True
    if bool(action.get('claim_takeover_allowed')):
        return True
    return bool(action.get('claimed_reclaimable'))
