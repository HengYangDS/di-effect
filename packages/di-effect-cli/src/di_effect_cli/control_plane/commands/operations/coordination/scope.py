"""Coordination action scope helpers.

Responsibility: normalize task, peer, subject, ref, and preview scopes for coordination actions.
Usage: imported by coordination command, reporting, ownership, and closeout helpers.
Boundary: pure scope derivation only; command mutation stays in ``command.py``.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_cli.control_plane.commands.operations.coordination.context_scope import (
    coordination_scope_refs,
)
from di_effect_cli.control_plane.commands.operations.coordination.context_scope import (
    coordination_scope_subject_ids,
)
from di_effect_core.normalize.tokens.sequences.lists import list_tokens

# ============================================================================
# Types and Constants
# ============================================================================

COORDINATION_PREVIEW_LIMIT = 2

# ============================================================================
# Public API
# ============================================================================


def coordination_claim_scope_preview(actions: List[Dict[str, object]]) -> str:
    """Return one short human-readable claim scope summary."""
    fragments: List[str] = []
    task_ids = coordination_task_ids(actions)
    if task_ids:
        fragments.append(preview_tokens(task_ids))
    subject_ids = coordination_scope_subject_ids(actions)
    if subject_ids:
        fragments.append(f'subjects {preview_tokens(subject_ids)}')
    refs = coordination_scope_refs(actions)
    if refs:
        fragments.append(f'refs {preview_tokens(refs)}')
    return '; '.join(fragments) or 'selected scope'


def coordination_tail_close_task_ids(entries: List[Dict[str, object]]) -> List[str]:
    """Return task ids from tail-close priority entries."""
    return [
        str(entry.get('task_id') or '').strip()
        for entry in entries
        if str(entry.get('task_id') or '').strip()
    ]


def coordination_action_matches_tail_close_scope(
    action: Dict[str, object],
    *,
    tail_close_task_ids: List[str],
) -> bool:
    """Return whether one action is entirely within the active tail-close scope."""
    action_task_ids = list_tokens(action.get('task_ids'))
    return bool(action_task_ids) and all(
        task_id in tail_close_task_ids for task_id in action_task_ids
    )


def coordination_task_ids(actions: List[Dict[str, object]]) -> List[str]:
    """Return stable unique task ids referenced by coordination actions."""
    task_ids: List[str] = []
    seen = set()
    for action in actions:
        for task_id in list_tokens(action.get('task_ids')):
            if task_id in seen:
                continue
            task_ids.append(task_id)
            seen.add(task_id)
    return task_ids


def coordination_peer_ids(
    actions: List[Dict[str, object]],
    *,
    agent_id: str,
) -> List[str]:
    """Return stable unique peer agent ids referenced by coordination actions."""
    peer_agent_ids: List[str] = []
    seen = set()
    for action in actions:
        for peer_agent_id in list_tokens(action.get('agent_ids')):
            if peer_agent_id == agent_id or peer_agent_id in seen:
                continue
            peer_agent_ids.append(peer_agent_id)
            seen.add(peer_agent_id)
    return peer_agent_ids


def preview_tokens(values: List[str], *, fallback: str = '') -> str:
    """Return a bounded comma-separated token preview."""
    tokens = [str(value).strip() for value in values if str(value).strip()]
    if not tokens:
        return fallback
    preview = ', '.join(tokens[:COORDINATION_PREVIEW_LIMIT])
    if len(tokens) > COORDINATION_PREVIEW_LIMIT:
        preview = f'{preview}, +{len(tokens) - COORDINATION_PREVIEW_LIMIT} more'
    return preview


def coordination_scope_fragment(action: Dict[str, object]) -> str:
    """Return non-task coordination scope details for report lines."""
    if list_tokens(action.get('task_ids')):
        return ''
    details: List[str] = []
    subject_ids = list_tokens(action.get('subject_ids'))
    if subject_ids:
        details.append('subjects {}'.format(', '.join(subject_ids)))
    refs = list_tokens(action.get('context_refs'))
    if refs:
        details.append('refs {}'.format(', '.join(refs)))
    if not details:
        return ''
    return '; {}'.format('; '.join(details))
