"""Coordination runtime shared support.

Responsibility: Hold reusable normalization, timing, and identity helpers for coordination state.
Usage: Import from coordination runtime modules that project or persist coordination metadata.
Boundary: Pure helper surface only; no file IO, event writes, or control-plane mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import timedelta
from pathlib import Path
from typing import Dict
from typing import Optional

from di_effect_cli.control_plane.core.time import parse_ts
from di_effect_core.normalize.tokens.sequences.lists import sorted_list_tokens

# ============================================================================
# Types and Constants
# ============================================================================

_COORDINATION_RUNTIME_VERSION = 3
_DEFAULT_BLOCKING_ESCALATION_SECONDS = 300
_DEFAULT_CLAIM_PROGRESS_TIMEOUT_SECONDS = 600
_RECLAIMABLE_CLAIM_STATES = {
    'orphaned',
    'stale-owner',
    'stuck-owner',
}

# ============================================================================
# Private Helpers
# ============================================================================


def _coordination_file(runtime_paths: object) -> Path:
    path = getattr(runtime_paths, 'coordination_file', None)
    if isinstance(path, Path):
        return path
    base_dir = getattr(runtime_paths, 'base_dir', None)
    if not isinstance(base_dir, Path):
        raise TypeError('runtime paths missing coordination_file/base_dir')
    return base_dir / 'coordination.json'


def _coordination_action_scope_key(action: Dict[str, object]) -> str:
    agent_ids = sorted_list_tokens(action.get('agent_ids'))
    if not agent_ids:
        return ''
    task_ids = sorted_list_tokens(action.get('task_ids'))
    reasons = sorted_list_tokens(action.get('reasons'))
    subject_ids = sorted_list_tokens(action.get('subject_ids'))
    context_refs = sorted_list_tokens(action.get('context_refs'))
    segments = ['agents={}'.format(','.join(agent_ids))]
    if task_ids:
        segments.append('tasks={}'.format(','.join(task_ids)))
    elif reasons:
        segments.append('reasons={}'.format(','.join(reasons)))
    else:
        segments.append('scope=shared')
    if not task_ids and subject_ids:
        segments.append('subjects={}'.format(','.join(subject_ids)))
    if not task_ids and context_refs:
        segments.append('refs={}'.format(','.join(context_refs)))
    return '|'.join(segments)


def _elapsed_seconds(start_ts: str, end_ts: str) -> Optional[int]:
    start = parse_ts(start_ts)
    end = parse_ts(end_ts)
    if start is None or end is None:
        return None
    return max(0, int((end - start).total_seconds()))


def _ts_plus_seconds(start_ts: str, seconds: int) -> str:
    start = parse_ts(start_ts)
    if start is None:
        return ''
    return (
        (start + timedelta(seconds=max(0, int(seconds or 0))))
        .isoformat()
        .replace(
            '+00:00',
            'Z',
        )
    )
