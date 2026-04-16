"""Shared kernel-compaction metadata contract.

Responsibility: Define and normalize the stable metadata fields that carry
kernel-compaction guidance across opportunities, task providers, control-plane,
and execution planning.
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

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'TASK_KERNEL_METADATA_BOOL_FIELDS',
    'TASK_KERNEL_METADATA_FIELDS',
    'TASK_KERNEL_METADATA_LIST_FIELDS',
    'TASK_KERNEL_METADATA_PRESERVE_EMPTY_FIELDS',
    'TASK_KERNEL_METADATA_TEXT_FIELDS',
    'merge_task_kernel_metadata_snapshots',
    'normalize_task_kernel_metadata_bool',
    'normalize_task_kernel_metadata_patch',
    'normalize_task_kernel_metadata_snapshot',
    'normalize_task_kernel_metadata_tokens',
]

# ============================================================================
# Constants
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
_MISSING = object()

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
            payload[field] = normalize_task_kernel_metadata_tokens(
                [
                    *normalize_task_kernel_metadata_tokens(payload.get(field)),
                    *normalize_task_kernel_metadata_tokens(snapshot.get(field)),
                ]
            )
    return payload


def normalize_task_kernel_metadata_patch(source: object) -> Dict[str, object]:
    """Return normalized metadata for fields explicitly present on the source."""
    payload: Dict[str, object] = {}
    for field in TASK_KERNEL_METADATA_FIELDS:
        raw = _source_value(source, field)
        if raw is _MISSING or raw is None:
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


def _source_value(source: object, key: str) -> object:
    source_mapping = _string_object_mapping(source)
    if source_mapping:
        if key in source_mapping:
            return source_mapping.get(key, _MISSING)
        payload = _string_object_mapping(source_mapping.get('payload'))
        if payload:
            return payload.get(key, _MISSING)
        return _MISSING
    return getattr(source, key, _MISSING)


def _string_object_mapping(value: object) -> Mapping[str, object]:
    """Return a typed string-key mapping view for dynamic payload access."""
    if isinstance(value, Mapping):
        return cast(Mapping[str, object], value)
    return {}


def _normalize_task_kernel_metadata_field(field: str, value: object) -> object:
    if field in TASK_KERNEL_METADATA_BOOL_FIELDS:
        return normalize_task_kernel_metadata_bool(value)
    if field in TASK_KERNEL_METADATA_LIST_FIELDS:
        return normalize_task_kernel_metadata_tokens(value)
    return str(value or '').strip()
