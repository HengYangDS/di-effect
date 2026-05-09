"""Coordination command reporting helpers.

Responsibility: render human-readable coordination action detail rows.
Usage: imported by ``coordination.command`` when producing command reports.
Boundary: presentation details only; state mutation and selection stay elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_cli.control_plane.commands.operations.coordination.scope import (
    coordination_scope_fragment,
)
from di_effect_cli.control_plane.commands.operations.coordination.scope import (
    coordination_tail_close_task_ids,
)
from di_effect_cli.control_plane.commands.operations.coordination.scope import preview_tokens
from di_effect_cli.control_plane.state.analysis.closeout.priority import tail_close_debt_label
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    coordination_action_blocking_claim_owner,
)
from di_effect_cli.control_plane.state.runtime.coordination_claims import (
    coordination_action_takeover_requires_force,
)
from di_effect_core.normalize.tokens.sequences.lists import list_tokens

# ============================================================================
# Public API
# ============================================================================


def coordination_ack_details(actions: List[Dict[str, object]]) -> List[str]:
    """Return human-readable acknowledgement detail lines."""
    details: List[str] = []
    for action in actions:
        kind = str(action.get('kind') or '').strip() or 'coordination'
        task_ids = list_tokens(action.get('task_ids'))
        agent_ids = list_tokens(action.get('agent_ids'))
        summary = '{}: agents {}'.format(kind, ', '.join(agent_ids))
        if task_ids:
            summary = '{}; tasks {}'.format(summary, ', '.join(task_ids))
        summary = f'{summary}{coordination_scope_fragment(action)}'
        details.append(summary)
    return details


def coordination_claim_report_details(
    claimed_actions: List[Dict[str, object]],
    *,
    blocked_claim_actions: List[Dict[str, object]],
    deferred_close_first_actions: List[Dict[str, object]],
    agent_id: str,
    tail_close_entries: List[Dict[str, object]],
) -> List[str]:
    """Return human-readable claim result detail lines."""
    details: List[str] = []
    for detail in _coordination_claim_details(claimed_actions):
        details.append(f'claimed: {detail}')
    for detail in _coordination_claim_deferred_details(
        deferred_close_first_actions,
        tail_close_entries=tail_close_entries,
    ):
        details.append(detail)
    for action in blocked_claim_actions:
        blocking_claim_owner = coordination_action_blocking_claim_owner(
            action,
            agent_id=agent_id,
        )
        kind = str(action.get('kind') or '').strip() or 'coordination'
        task_ids = list_tokens(action.get('task_ids'))
        pending_peer_ids = list_tokens(action.get('pending_observation_agent_ids'))
        summary = f'skipped: {kind}'
        if task_ids:
            summary = '{}; tasks {}'.format(summary, ', '.join(task_ids))
        summary = f'{summary}{coordination_scope_fragment(action)}'
        if pending_peer_ids:
            summary = '{}; pending peers {}'.format(summary, ', '.join(pending_peer_ids))
        if blocking_claim_owner:
            summary = f'{summary}; active owner {blocking_claim_owner}'
        if coordination_action_takeover_requires_force(action, agent_id=agent_id):
            summary = f'{summary}; force required'
        details.append(summary)
    return details


# ============================================================================
# Private Helpers
# ============================================================================


def _coordination_claim_details(actions: List[Dict[str, object]]) -> List[str]:
    details: List[str] = []
    for action in actions:
        kind = str(action.get('kind') or '').strip() or 'coordination'
        task_ids = list_tokens(action.get('task_ids'))
        pending_peer_ids = list_tokens(action.get('pending_observation_agent_ids'))
        summary = '{}: agents {}'.format(
            kind,
            ', '.join(list_tokens(action.get('agent_ids'))),
        )
        if task_ids:
            summary = '{}; tasks {}'.format(summary, ', '.join(task_ids))
        summary = f'{summary}{coordination_scope_fragment(action)}'
        if pending_peer_ids:
            summary = '{}; pending peers {}'.format(summary, ', '.join(pending_peer_ids))
        reclaimed_from_agent_id = str(action.get('reclaimed_from_agent_id') or '').strip()
        if reclaimed_from_agent_id:
            summary = f'{summary}; reclaimed from {reclaimed_from_agent_id}'
        details.append(summary)
    return details


def _coordination_claim_deferred_details(
    actions: List[Dict[str, object]],
    *,
    tail_close_entries: List[Dict[str, object]],
) -> List[str]:
    tail_close_task_ids = coordination_tail_close_task_ids(tail_close_entries)
    if not actions or not tail_close_task_ids:
        return []
    debt_label = tail_close_debt_label(tail_close_entries)
    scope_preview = preview_tokens(tail_close_task_ids, fallback='current tail-close scope')
    details: List[str] = []
    for action in actions:
        kind = str(action.get('kind') or '').strip() or 'coordination'
        task_ids = list_tokens(action.get('task_ids'))
        pending_peer_ids = list_tokens(action.get('pending_observation_agent_ids'))
        summary = 'deferred: {}: agents {}'.format(
            kind,
            ', '.join(list_tokens(action.get('agent_ids'))),
        )
        if task_ids:
            summary = '{}; tasks {}'.format(summary, ', '.join(task_ids))
        summary = f'{summary}{coordination_scope_fragment(action)}'
        if pending_peer_ids:
            summary = '{}; pending peers {}'.format(summary, ', '.join(pending_peer_ids))
        summary = f'{summary}; {debt_label} on {scope_preview}'
        details.append(summary)
    return details
