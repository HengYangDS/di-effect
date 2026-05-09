"""Multi-agent radar line builders for coordination view rendering."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List

from di_effect_cli.control_plane.core.text import preview_text
from di_effect_cli.control_plane.core.text import preview_tokens
from di_effect_cli.control_plane.state.views.coordination.awareness.views import (
    normalized_agent_views,
)
from di_effect_cli.control_plane.state.views.coordination.text import sync_target_preview
from di_effect_core.normalize.projection.mapping import mapping_list
from di_effect_core.normalize.tokens.numbers import non_negative_int_token
from di_effect_core.normalize.tokens.sequences.lists import list_tokens

# ============================================================================
# Types and Constants
# ============================================================================

_AGENT_PREVIEW_LIMIT = 6

# ============================================================================
# Private Helpers
# ============================================================================


def _coordination_radar_lines(
    awareness: Dict[str, object],
    *,
    selected_agent_id: str,
) -> List[str]:
    agent_views = normalized_agent_views(awareness)
    if not agent_views:
        return []
    lines: List[str] = []
    for index, agent_key in enumerate(sorted(agent_views)):
        if index >= _AGENT_PREVIEW_LIMIT:
            lines.append(
                '{} more tracked agent{} omitted.'.format(
                    len(agent_views) - index,
                    '' if len(agent_views) - index == 1 else 's',
                )
            )
            break
        agent_view = dict(agent_views.get(agent_key) or {})
        lines.append(_coordination_radar_line(agent_key, agent_view, selected_agent_id))
    return lines


def _coordination_radar_line(
    agent_key: str,
    agent_view: Dict[str, object],
    selected_agent_id: str,
) -> str:
    """Return one compact coordination radar line."""
    _coordination_radar_parts(agent_view)
    prefix = '[selected] ' if selected_agent_id and agent_key == selected_agent_id else ''
    return f'{prefix}{agent_key}: {agent_key}'


def _coordination_radar_parts(agent_view: Dict[str, object]) -> List[str]:
    """Return summary fragments for one coordination radar line."""
    parts: List[str] = []
    active_task_ids = list_tokens(agent_view.get('active_task_ids'))
    coordination_task_ids = list_tokens(agent_view.get('coordination_task_ids'))
    responsible_task_ids = list_tokens(agent_view.get('responsible_task_ids'))
    if active_task_ids:
        parts.append(f'active={preview_tokens(active_task_ids)}')
    elif coordination_task_ids:
        parts.append(f'coordination={preview_tokens(coordination_task_ids)}')
    elif responsible_task_ids:
        parts.append(f'responsible={preview_tokens(responsible_task_ids)}')
    progress_fragment = _coordination_progress_fragment(agent_view)
    if progress_fragment:
        parts.append(f'progress={progress_fragment}')
    unread_count = non_negative_int_token(agent_view.get('unread_count'))
    if unread_count:
        parts.append(f'unread={unread_count}')
    observation_fragment = _coordination_observation_fragment(agent_view)
    if observation_fragment:
        parts.append(f'obs={observation_fragment}')
    _append_preview_part(parts, 'handoffs', list_tokens(agent_view.get('handoff_task_ids')))
    _append_preview_part(parts, 'closeout', list_tokens(agent_view.get('closeout_gap_task_ids')))
    _append_preview_part(
        parts,
        'break-glass',
        list_tokens(agent_view.get('break_glass_task_ids')),
    )
    _append_preview_part(parts, 'conflicts', list_tokens(agent_view.get('conflict_task_ids')))
    sync_targets = mapping_list(agent_view.get('sync_targets'))
    if sync_targets:
        parts.append(f'sync={sync_target_preview(sync_targets)}')
    return parts or ['no active coordination items']


def _coordination_observation_fragment(agent_view: Dict[str, object]) -> str:
    """Return the observation fragment for one coordination radar line."""
    observation_state = str(agent_view.get('observation_state') or '').strip()
    if not observation_state or observation_state == 'current':
        return ''
    observation_lag_seconds = non_negative_int_token(agent_view.get('observation_lag_seconds'))
    if observation_lag_seconds > 0:
        return f'{observation_state}+{observation_lag_seconds}s'
    return observation_state


def _append_preview_part(parts: List[str], label: str, values: List[str]) -> None:
    """Append one preview fragment when the token list is non-empty."""
    if values:
        parts.append(f'{label}={preview_tokens(values)}')


def _coordination_progress_fragment(agent_view: Dict[str, object]) -> str:
    """Return one compact progress fragment for coordination radar output."""
    summary = preview_text(agent_view.get('progress_summary'), limit=52)
    progress_stale = bool(agent_view.get('progress_stale'))
    progress_age_seconds = non_negative_int_token(agent_view.get('progress_age_seconds'))
    if summary:
        if progress_stale and progress_age_seconds > 0:
            return f'{summary} [stale {progress_age_seconds}s]'
        if progress_stale:
            return f'{summary} [stale]'
        return summary
    phase = str(agent_view.get('progress_phase') or '').strip()
    if not phase:
        return ''
    if progress_stale and progress_age_seconds > 0:
        return f'{phase} [stale {progress_age_seconds}s]'
    if progress_stale:
        return f'{phase} [stale]'
    return phase
