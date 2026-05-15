"""Compact coordination brief projection.

Responsibility: build a small active coordination hotset for sync-state consumers.
Usage: import from sync-state payload assembly for agent and host polling.
Boundary: pure projection only; no runtime sync, archive mutation, or event writing.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_core.normalize.tokens.numbers import int_token
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.text import text_token
from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

COORDINATION_BRIEF_SCHEMA_VERSION = 'di-effect.coordination-brief.v1'
DEFAULT_COORDINATION_BRIEF_ACTION_LIMIT = 5
_SUMMARY_FIELDS = (
    'coordination_actions',
    'acked_coordination_actions',
    'claimed_coordination_actions',
    'reclaimable_coordination_actions',
    'escalated_coordination_actions',
)

# ============================================================================
# Public API
# ============================================================================


def coordination_brief_payload(
    awareness: Dict[str, object],
    *,
    max_actions: int = DEFAULT_COORDINATION_BRIEF_ACTION_LIMIT,
) -> Dict[str, object]:
    """Return a bounded active coordination brief for low-token consumers."""
    awareness = mapping_or_empty(awareness)
    actions = _action_rows(awareness.get('coordination_actions'))
    action_limit = max(0, int_token(max_actions))
    visible_actions = actions[:action_limit]
    return {
        'schema_version': COORDINATION_BRIEF_SCHEMA_VERSION,
        'scope': 'active-coordination-hotset',
        'archive_policy': {
            'active_payload': 'bounded-hotset',
            'resolved_payload': 'chronicle-or-runtime-archive',
            'stale_payload': 'summarize-before-agent-context',
        },
        'context_budget': {
            'max_actions': action_limit,
            'total_action_count': len(actions),
            'omitted_action_count': max(0, len(actions) - len(visible_actions)),
        },
        'summary': _summary_payload(mapping_or_empty(awareness.get('summary')), len(actions)),
        'actions': visible_actions,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _summary_payload(summary: Dict[str, object], action_count: int) -> Dict[str, object]:
    payload = {}
    for field_name in _SUMMARY_FIELDS:
        payload[field_name] = int_token(summary.get(field_name))
    if not payload.get('coordination_actions'):
        payload['coordination_actions'] = action_count
    return payload


def _action_rows(value: object) -> List[Dict[str, object]]:
    if not isinstance(value, list):
        return []
    rows = []
    for item in value:
        if not isinstance(item, dict):
            continue
        rows.append(_action_row(item))
    return rows


def _action_row(action: Dict[str, object]) -> Dict[str, object]:
    return {
        'kind': text_token(action.get('kind')),
        'severity': text_token(action.get('severity')),
        'agent_ids': list_tokens(action.get('agent_ids')),
        'task_ids': list_tokens(action.get('task_ids')),
        'subject_ids': list_tokens(action.get('subject_ids')),
        'context_refs': list_tokens(action.get('context_refs')),
        'acked': bool(action.get('acked')),
        'claimed': bool(action.get('claimed')),
        'claimed_by_agent_id': text_token(action.get('claimed_by_agent_id')),
        'claim_state': text_token(action.get('claim_state')),
        'claimed_reclaimable': bool(action.get('claimed_reclaimable')),
        'escalated': bool(action.get('escalated')),
    }
