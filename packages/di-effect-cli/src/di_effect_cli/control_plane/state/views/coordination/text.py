"""Coordination presentation primitives.

Responsibility: Render compact coordination text fragments from already-derived view payloads.
Usage: Import from view modules that need token previews or sync-target summaries.
Boundary: Pure formatting only; no control-plane reads, writes, or awareness projection.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_cli.control_plane.core.text import preview_text
from di_effect_cli.control_plane.core.text import preview_tokens
from di_effect_core.normalize.numbers import normalize_int
from di_effect_core.normalize.tokens.sequences.lists import list_tokens
from di_effect_core.normalize.tokens.text import text_token

# ============================================================================
# Types and Constants
# ============================================================================

_DEFAULT_SYNC_TARGET_PREVIEW_LIMIT = 3

# ============================================================================
# Public API
# ============================================================================


def sync_target_brief(target: Dict[str, object]) -> str:
    """Return a compact sync target label."""
    agent_id = text_token(target.get('agent_id')) or 'unknown'
    task_ids = list_tokens(target.get('task_ids'))
    reasons = list_tokens(target.get('reasons'))
    details: List[str] = []
    peer_summary = _sync_target_peer_summary(target)
    if peer_summary:
        details.append(peer_summary)
    peer_unread_count = max(0, normalize_int(target.get('peer_unread_count'), default=0))
    if peer_unread_count:
        details.append(f'peer unread {peer_unread_count}')
    elif task_ids:
        details.append(preview_tokens(task_ids))
    if reasons:
        details.append('/'.join(reasons[:2]))
    if not details:
        return agent_id
    return '{} ({})'.format(agent_id, '; '.join(details))


def sync_target_detail(target: Dict[str, object]) -> str:
    """Return a detailed sync target label."""
    agent_id = text_token(target.get('agent_id')) or 'unknown'
    task_ids = list_tokens(target.get('task_ids'))
    reasons = list_tokens(target.get('reasons'))
    details: List[str] = []
    if task_ids:
        details.append(f'tasks {preview_tokens(task_ids)}')
    details.extend(_sync_target_peer_details(target))
    peer_unread_count = max(0, normalize_int(target.get('peer_unread_count'), default=0))
    peer_unread_task_ids = list_tokens(target.get('peer_unread_task_ids'))
    if peer_unread_count:
        unread_detail = 'peer has {} unread coordination update{}'.format(
            peer_unread_count,
            '' if peer_unread_count == 1 else 's',
        )
        if peer_unread_task_ids:
            unread_detail = f'{unread_detail} on tasks {preview_tokens(peer_unread_task_ids)}'
        details.append(unread_detail)
    if reasons:
        details.append('reasons {}'.format(', '.join(reasons[:3])))
    if not details:
        return agent_id
    return '{} on {}'.format(agent_id, '; '.join(details))


def sync_target_preview(
    sync_targets: List[Dict[str, object]],
    *,
    limit: int = _DEFAULT_SYNC_TARGET_PREVIEW_LIMIT,
    overflow: str = 'count',
) -> str:
    """Return a compact preview for sync targets."""
    if not sync_targets:
        return ''
    preview_limit = max(1, normalize_int(limit, default=_DEFAULT_SYNC_TARGET_PREVIEW_LIMIT))
    preview = ', '.join([sync_target_brief(target) for target in sync_targets[:preview_limit]])
    omitted = len(sync_targets) - preview_limit
    if omitted <= 0:
        return preview
    if text_token(overflow) == 'ellipsis':
        return f'{preview}, ...'
    return f'{preview}, +{omitted} more'


# ============================================================================
# Private Helpers
# ============================================================================


def _sync_target_peer_summary(target: Dict[str, object]) -> str:
    peer_progress_stale = bool(target.get('peer_progress_stale'))
    peer_progress_age_seconds = max(
        0,
        normalize_int(target.get('peer_progress_age_seconds'), default=0),
    )
    peer_progress_summary = text_token(target.get('peer_progress_summary'))
    if peer_progress_summary:
        label = 'progress'
        if peer_progress_stale:
            label = (
                f'stale progress {peer_progress_age_seconds}s'
                if peer_progress_age_seconds > 0
                else 'stale progress'
            )
        return f'{label} {preview_text(peer_progress_summary, limit=56)}'
    peer_progress_phase = text_token(target.get('peer_progress_phase'))
    if peer_progress_phase:
        stale_suffix = (
            f' (stale {peer_progress_age_seconds}s)'
            if peer_progress_stale and peer_progress_age_seconds > 0
            else ' (stale)'
            if peer_progress_stale
            else ''
        )
        return f'phase {peer_progress_phase}{stale_suffix}'
    if peer_progress_stale:
        return (
            f'progress stale {peer_progress_age_seconds}s'
            if peer_progress_age_seconds > 0
            else 'progress stale'
        )
    peer_active_task_ids = list_tokens(target.get('peer_active_task_ids'))
    if peer_active_task_ids:
        return f'active {preview_tokens(peer_active_task_ids)}'
    peer_coordination_task_ids = list_tokens(target.get('peer_coordination_task_ids'))
    if peer_coordination_task_ids:
        return f'coordination {preview_tokens(peer_coordination_task_ids)}'
    peer_responsible_task_ids = list_tokens(target.get('peer_responsible_task_ids'))
    if peer_responsible_task_ids:
        return f'responsible {preview_tokens(peer_responsible_task_ids)}'
    return ''


def _sync_target_peer_details(target: Dict[str, object]) -> List[str]:
    details = _sync_target_peer_progress_details(target)
    details.extend(_sync_target_peer_task_details(target))
    if bool(target.get('peer_stale')):
        details.append('peer heartbeat stale')
    return details


def _sync_target_peer_progress_details(target: Dict[str, object]) -> List[str]:
    details: List[str] = []
    peer_progress_age_seconds = max(
        0,
        normalize_int(target.get('peer_progress_age_seconds'), default=0),
    )
    if bool(target.get('peer_progress_stale')):
        details.append(
            f'peer progress stale ({peer_progress_age_seconds}s)'
            if peer_progress_age_seconds > 0
            else 'peer progress stale'
        )
    for label, field, limit in (
        ('peer phase', 'peer_progress_phase', 0),
        ('peer progress', 'peer_progress_summary', 72),
        ('peer next', 'peer_progress_next_step', 64),
    ):
        text = text_token(target.get(field))
        if not text:
            continue
        details.append(
            f'{label} {text}' if limit == 0 else f'{label} {preview_text(text, limit=limit)}'
        )
    peer_progress_blockers = list_tokens(target.get('peer_progress_blockers'))
    if peer_progress_blockers:
        details.append(f'peer blockers {preview_tokens(peer_progress_blockers)}')
    return details


def _sync_target_peer_task_details(target: Dict[str, object]) -> List[str]:
    details: List[str] = []
    peer_active_task_ids = list_tokens(target.get('peer_active_task_ids'))
    peer_coordination_task_ids = list_tokens(target.get('peer_coordination_task_ids'))
    peer_responsible_task_ids = list_tokens(target.get('peer_responsible_task_ids'))
    if peer_active_task_ids:
        details.append(f'peer active {preview_tokens(peer_active_task_ids)}')
    if peer_coordination_task_ids:
        details.append(f'peer coordination {preview_tokens(peer_coordination_task_ids)}')
    if peer_responsible_task_ids and not peer_active_task_ids:
        details.append(f'peer responsible {preview_tokens(peer_responsible_task_ids)}')
    return details
