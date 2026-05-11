"""Agent-specific line builders for coordination view rendering."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Optional

from di_effect_cli.control_plane.state.views.coordination.awareness.observation import (
    observation_followup_command,
)
from di_effect_cli.control_plane.state.views.coordination.text import sync_target_detail
from di_effect_core.normalize.projection.mapping import mapping_list
from di_effect_core.normalize.tokens.numbers import non_negative_int_token
from di_effect_core.normalize.tokens.sequences.lists import list_tokens

# ============================================================================
# Types and Constants
# ============================================================================

_SYNC_TARGET_PREVIEW_LIMIT = 3

# ============================================================================
# Private Helpers
# ============================================================================


def _candidate_coordination_lines(
    agent_view: Dict[str, object],
    candidate_task_id: str,
) -> List[str]:
    task_id = str(candidate_task_id or '').strip()
    if not task_id:
        return []
    lines: List[str] = []
    handoff_task_ids = list_tokens(agent_view.get('handoff_task_ids'))
    if task_id in handoff_task_ids:
        lines.append(f'Recommended task {task_id} already has a handoff capsule ready.')
    closeout_gap_task_ids = list_tokens(agent_view.get('closeout_gap_task_ids'))
    if task_id in closeout_gap_task_ids:
        lines.append(
            f'Recommended task {task_id} still has handoff closeout gaps that should be closed first.'
        )
    conflict_task_ids = list_tokens(agent_view.get('conflict_task_ids'))
    if task_id in conflict_task_ids:
        lines.append(
            f'Recommended task {task_id} has an active coordination conflict that should be resolved first.'
        )
    for target in mapping_list(agent_view.get('sync_targets')):
        if task_id not in list_tokens(target.get('task_ids')):
            continue
        lines.append(f'Recommended task {task_id} should sync with {sync_target_detail(target)}.')
    return lines


def _sync_target_lines(sync_targets: List[Dict[str, object]]) -> List[str]:
    if not sync_targets:
        return []
    lines = [
        f'Sync with {sync_target_detail(target)}.'
        for target in sync_targets[:_SYNC_TARGET_PREVIEW_LIMIT]
    ]
    if len(sync_targets) > _SYNC_TARGET_PREVIEW_LIMIT:
        lines.append(
            '{} more sync target{} pending.'.format(
                len(sync_targets) - _SYNC_TARGET_PREVIEW_LIMIT,
                '' if len(sync_targets) - _SYNC_TARGET_PREVIEW_LIMIT == 1 else 's',
            )
        )
    return lines


def _agent_inbox_lines(agent_view: Dict[str, object]) -> List[str]:
    inbox = mapping_list(agent_view.get('inbox'))
    if not inbox:
        return []
    lines: List[str] = []
    for item in inbox[:4]:
        summary = str(item.get('summary') or '').strip()
        if not summary:
            continue
        severity = str(item.get('severity') or 'info').strip() or 'info'
        related_agent_id = str(item.get('related_agent_id') or '').strip()
        suffix = f' [{related_agent_id}]' if related_agent_id else ''
        lines.append(f'Inbox {severity}: {summary.rstrip(".")}{suffix}.')
    return lines


def _observation_lines(
    agent_view: Dict[str, object],
    *,
    candidate_task_id: str = '',
) -> List[str]:
    summary = str(agent_view.get('observation_summary') or '').strip()
    if not summary:
        return []
    lines = [f'Observation {summary}.']
    followup_command = observation_followup_command(
        agent_view,
        task_id=candidate_task_id,
    )
    if followup_command:
        lines.append(f'Observe current coordination with `{followup_command}`.')
    return lines


def _progress_lines(agent_view: Dict[str, object]) -> List[str]:
    """Return rendered live-progress lines for one agent view."""
    lines: List[str] = []
    summary = str(agent_view.get('progress_summary') or '').strip()
    if summary:
        lines.append(f'Progress {summary.rstrip(".")}.')
    next_step = str(agent_view.get('progress_next_step') or '').strip()
    if next_step:
        lines.append(f'Next step: {next_step.rstrip(".")}.')
    blockers = list_tokens(agent_view.get('progress_blockers'))
    if blockers:
        lines.append('Reported blockers: {}.'.format('; '.join(blockers[:3])))
    if bool(agent_view.get('progress_stale')):
        progress_age_seconds = non_negative_int_token(agent_view.get('progress_age_seconds'))
        if progress_age_seconds > 0:
            lines.append(
                f'Progress freshness is stale; last semantic update was {progress_age_seconds}s ago.'
            )
        else:
            lines.append('Progress freshness is stale; publish a fresh semantic update.')
    return lines


def _merge_agent_view(
    agent_view: Optional[Dict[str, object]],
    override: Dict[str, object],
    *,
    agent_id: str,
) -> Dict[str, object]:
    merged = dict(agent_view or {'agent_id': str(agent_id or '').strip()})
    for key, value in override.items():
        merged[key] = value
    return merged


def _observed_marker(agent_view: Dict[str, object]) -> str:
    event_id = str(agent_view.get('observed_event_id') or '').strip()
    observed_ts = str(agent_view.get('observed_ts') or '').strip()
    if event_id and observed_ts:
        return f'{event_id} @ {observed_ts}'
    return event_id or observed_ts
