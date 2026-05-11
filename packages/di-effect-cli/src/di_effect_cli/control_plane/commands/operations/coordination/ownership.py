"""Coordination claim ownership helpers.

Responsibility: identify and explain active peer claim ownership blockers.
Usage: imported by ``coordination.command`` before claim mutation.
Boundary: ownership diagnostics only; claim mutation stays in runtime state owners.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_cli.control_plane.commands.operations.coordination.scope import (
    COORDINATION_PREVIEW_LIMIT,
)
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


def blocked_coordination_claim_actions(
    actions: List[Dict[str, object]],
    *,
    agent_id: str,
) -> List[Dict[str, object]]:
    """Return actions currently owned by a blocking peer claim."""
    blocked: List[Dict[str, object]] = []
    for action in actions:
        if coordination_action_blocking_claim_owner(action, agent_id=agent_id):
            blocked.append(action)
    return blocked


def blocked_coordination_claim_message(
    actions: List[Dict[str, object]],
    *,
    agent_id: str,
) -> str:
    """Return one operator-facing message for blocked claim attempts."""
    previews: List[str] = []
    for action in actions[:COORDINATION_PREVIEW_LIMIT]:
        blocking_claim_owner = coordination_action_blocking_claim_owner(
            action,
            agent_id=agent_id,
        )
        task_ids = list_tokens(action.get('task_ids'))
        task_fragment = ' on {}'.format(', '.join(task_ids)) if task_ids else ''
        kind = str(action.get('kind') or '').strip() or 'coordination'
        preview = f'{kind}{task_fragment} by {blocking_claim_owner}'
        if coordination_action_takeover_requires_force(action, agent_id=agent_id):
            preview = f'{preview}; force required'
        previews.append(preview)
    preview = ', '.join(previews)
    if len(actions) > COORDINATION_PREVIEW_LIMIT:
        preview = f'{preview}, +{len(actions) - COORDINATION_PREVIEW_LIMIT} more'
    return (
        'Active peer claim already owns this coordination debt ({}). Use --force to override.'
    ).format(preview or 'claimed by another agent')
