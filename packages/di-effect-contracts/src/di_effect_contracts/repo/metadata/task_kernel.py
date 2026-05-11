"""Shared task-kernel metadata schema.

Responsibility: Define and normalize the stable metadata fields that carry kernel-compaction guidance across opportunities, task providers, control-plane, and execution planning.
Usage: Import constants and helpers when reading or writing task-like payloads.
Boundary: Pure metadata normalization only; no IO, scoring, or markdown rendering.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping
from typing import cast

from di_effect_contracts.repo.payloads.access import MISSING
from di_effect_contracts.repo.payloads.access import source_value

# ============================================================================
# Types and Constants
# ============================================================================

TASK_KERNEL_METADATA_TEXT_FIELDS = ('recommended_lane',)
TASK_KERNEL_METADATA_BOOL_FIELDS = ('kernel_compaction_frontload', 'compaction_required')
TASK_KERNEL_METADATA_LIST_FIELDS = ('transition_reuse_decisions', 'subject_ids', 'transition_ids')
TASK_KERNEL_METADATA_FIELDS = (
    *TASK_KERNEL_METADATA_TEXT_FIELDS,
    *TASK_KERNEL_METADATA_BOOL_FIELDS,
    *TASK_KERNEL_METADATA_LIST_FIELDS,
)
TASK_KERNEL_METADATA_PRESERVE_EMPTY_FIELDS = (
    *TASK_KERNEL_METADATA_TEXT_FIELDS,
    *TASK_KERNEL_METADATA_LIST_FIELDS,
)
_TRUE_TOKENS = {'1', 'true', 'yes', 'on'}

# ============================================================================
# Public API
# ============================================================================


def normalize_task_kernel_metadata_snapshot(source: object) -> Dict[str, object]:
    """Return full normalized metadata with defaults for every field."""
    payload = _task_kernel_metadata_defaults()
    payload.update(normalize_task_kernel_metadata_patch(source))
    return payload


def merge_task_kernel_metadata_snapshots(*sources: object) -> Dict[str, object]:
    """Return one merged metadata snapshot from explicit and derived sources.

    Merge semantics:
    - first non-empty text value wins;
    - bool fields are OR-composed;
    - list fields are concatenated then normalized/deduplicated in encounter order.
    """
    payload = _task_kernel_metadata_defaults()
    for source in sources:
        snapshot = normalize_task_kernel_metadata_snapshot(source)
        text_value = str(snapshot.get('recommended_lane') or '').strip()
        if text_value and not str(payload.get('recommended_lane') or '').strip():
            payload['recommended_lane'] = text_value
        for field in TASK_KERNEL_METADATA_BOOL_FIELDS:
            payload[field] = bool(payload.get(field)) or bool(snapshot.get(field))
        for field in TASK_KERNEL_METADATA_LIST_FIELDS:
            existing = normalize_task_kernel_metadata_tokens(payload.get(field))
            incoming = normalize_task_kernel_metadata_tokens(snapshot.get(field))
            payload[field] = normalize_task_kernel_metadata_tokens([*existing, *incoming])
    return payload


def normalize_task_kernel_metadata_patch(source: object) -> Dict[str, object]:
    """Return normalized metadata for fields explicitly present on the source."""
    payload: Dict[str, object] = {}
    for field in TASK_KERNEL_METADATA_FIELDS:
        raw = source_value(source, field)
        if raw is MISSING or raw is None:
            continue
        payload[field] = _normalize_task_kernel_metadata_field(field, raw)
    return payload


def normalize_task_kernel_metadata_bool(value: object) -> bool:
    """Normalize bool-like metadata values from task/event payloads."""
    if isinstance(value, bool):
        return value
    return str(value or '').strip().lower() in _TRUE_TOKENS


def normalize_task_kernel_metadata_tokens(value: object) -> List[str]:
    """Normalize comma-separated/list metadata values to stable ordered tokens."""
    if isinstance(value, str):
        items = value.split(',')
    elif isinstance(value, (list, tuple)):
        items = list(value)
    else:
        return []
    rows: List[str] = []
    seen = set()
    for item in items:
        token = str(item or '').strip()
        if not token or token in seen:
            continue
        seen.add(token)
        rows.append(token)
    return rows


# ============================================================================
# Private Helpers
# ============================================================================


def _task_kernel_metadata_defaults() -> Dict[str, object]:
    return {
        'recommended_lane': '',
        'kernel_compaction_frontload': False,
        'compaction_required': False,
        'transition_reuse_decisions': [],
        'subject_ids': [],
        'transition_ids': [],
    }


def _normalize_task_kernel_metadata_field(field: str, value: object) -> object:
    if field in TASK_KERNEL_METADATA_BOOL_FIELDS:
        return normalize_task_kernel_metadata_bool(value)
    if field in TASK_KERNEL_METADATA_LIST_FIELDS:
        return normalize_task_kernel_metadata_tokens(value)
    return str(value or '').strip()
