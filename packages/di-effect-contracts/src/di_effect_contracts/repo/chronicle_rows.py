"""Chronicle row normalization contracts.

Responsibility: Normalize chronicle row tokens so report and telemetry surfaces share one contract.
Usage: Use from scripts and tooling helpers that aggregate `kernel.chronicle` rows.
Boundary: Row normalization only; no IO or reporting side effects.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from typing import Dict
from typing import List

from di_effect_contracts.repo.task_kernel_metadata import TASK_KERNEL_METADATA_LIST_FIELDS
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_snapshot
from di_effect_contracts.repo.task_kernel_metadata import normalize_task_kernel_metadata_tokens

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'chronicle_compaction_required',
    'chronicle_entry_kind',
    'chronicle_is_event',
    'chronicle_row_timestamp',
    'chronicle_row_tokens',
    'chronicle_row_type',
    'chronicle_string_tokens',
    'chronicle_task_kernel_metadata_snapshot',
    'chronicle_transition_reuse_decisions',
]

# ============================================================================
# Public API
# ============================================================================


def chronicle_row_type(row: Dict[str, object]) -> str:
    """Return one chronicle row type token."""
    return str(row.get('type') or '').strip()


def chronicle_is_event(row: Dict[str, object]) -> bool:
    """Return whether one row is a kernel chronicle event."""
    return chronicle_row_type(row) == 'kernel.chronicle'


def chronicle_entry_kind(row: Dict[str, object]) -> str:
    """Return one chronicle entry kind token."""
    return str(row.get('entry_kind') or '').strip()


def chronicle_row_timestamp(row: Dict[str, object]) -> str:
    """Return the most specific timestamp available for one chronicle row."""
    for key in ('recorded_at_utc', 'generated_at_utc'):
        token = str(row.get(key) or '').strip()
        if token:
            return token
    return ''


def chronicle_string_tokens(value: object) -> List[str]:
    """Return non-empty string tokens from one list-like or scalar value."""
    if isinstance(value, str):
        token = value.strip()
        return [token] if token else []
    if not isinstance(value, (list, tuple)):
        return []
    return [str(item).strip() for item in value if str(item).strip()]


def chronicle_row_tokens(row: Dict[str, object], *, key: str) -> List[str]:
    """Return normalized token lists from one chronicle row with compatibility fallbacks."""
    if key in TASK_KERNEL_METADATA_LIST_FIELDS:
        return list(chronicle_task_kernel_metadata_snapshot(row).get(key) or [])
    values = row.get(key)
    if key == 'subject_ids' and not isinstance(values, (list, tuple)):
        values = row.get('pivot_ids')
    if key == 'transition_ids' and not isinstance(values, (list, tuple)):
        stage = str(row.get('stage') or '').strip()
        subject_ids = chronicle_row_tokens(row, key='subject_ids')
        transition_token = _transition_id(stage, subject_ids) if subject_ids else ''
        return [transition_token] if transition_token else []
    if key == 'transition_reuse_decisions' and not isinstance(values, (list, tuple, str)):
        values = row.get('reuse_decision')
    return chronicle_string_tokens(values)


def chronicle_transition_reuse_decisions(row: Dict[str, object]) -> List[str]:
    """Return normalized reuse decisions for one chronicle row."""
<<<<<<< HEAD
    return list(chronicle_task_kernel_metadata_snapshot(row).get('transition_reuse_decisions') or [])
||||||| cdf0a5b61
=======
    return list(
        chronicle_task_kernel_metadata_snapshot(row).get('transition_reuse_decisions') or []
    )
>>>>>>> dev


def chronicle_compaction_required(row: Dict[str, object]) -> bool:
    """Return whether one chronicle row marks compaction as required."""
    return bool(chronicle_task_kernel_metadata_snapshot(row).get('compaction_required'))


def chronicle_task_kernel_metadata_snapshot(row: Dict[str, object]) -> Dict[str, object]:
    """Return one normalized kernel metadata snapshot from a chronicle row.

    Chronicle compatibility rules:
    - `pivot_ids` backfills `subject_ids`;
    - `reuse_decision` backfills `transition_reuse_decisions`;
    - missing `transition_ids` derive from `stage + subject_ids`;
    - `kernel_compaction_frontload` implies `compaction_required`.
    """
    payload = dict(row)
    raw_subject_ids = payload.get('subject_ids')
    if not isinstance(raw_subject_ids, (list, tuple, str)):
        raw_subject_ids = payload.get('pivot_ids')
    subject_ids = normalize_task_kernel_metadata_tokens(raw_subject_ids)
    if subject_ids:
        payload['subject_ids'] = subject_ids
    transition_ids = payload.get('transition_ids')
    if not isinstance(transition_ids, (list, tuple, str)):
        stage = str(payload.get('stage') or '').strip()
        transition_id = _transition_id(stage, subject_ids) if stage and subject_ids else ''
        if transition_id:
            payload['transition_ids'] = [transition_id]
    if not isinstance(payload.get('transition_reuse_decisions'), (list, tuple, str)):
        payload['transition_reuse_decisions'] = payload.get('reuse_decision')
    if payload.get('kernel_compaction_frontload') and not payload.get('compaction_required'):
        payload['compaction_required'] = True
    return normalize_task_kernel_metadata_snapshot(payload)


def _ordered_unique_tokens(values: Sequence[object]) -> List[str]:
    """Return stripped unique tokens while preserving first-seen order."""
    tokens: List[str] = []
    seen = set()
    for value in values:
        token = str(value or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        tokens.append(token)
    return tokens


def _transition_id(stage: object, subject_ids: Sequence[object]) -> str:
    """Build a stable transition identifier from stage and subject ids."""
    stage_token = str(stage or '').strip() or 'unknown'
    ordered_subject_ids = _ordered_unique_tokens(subject_ids)
    if not ordered_subject_ids:
        return 'transition.{0}.unresolved'.format(stage_token)
    return 'transition.{0}.{1}'.format(stage_token, '__'.join(ordered_subject_ids))
