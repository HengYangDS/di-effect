"""Chronicle reference carrier compaction helpers.

Responsibility: bound high-cardinality Chronicle reference fields in row and payload carriers.
Usage: import from Chronicle envelope, loading, and physical compaction paths.
Boundary: pure mapping projection only; no filesystem IO or Chronicle input selection.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

CHRONICLE_REF_PREVIEW_LIMIT = 100
TOP_LEVEL_REFERENCE_FIELD_SPECS = (
    (
        'inscription_refs',
        'inscription_ref_count',
        'inscription_refs_truncated',
        'inscription_ref_preview_limit',
    ),
    (
        'paths',
        'path_ref_count',
        'paths_truncated',
        'path_ref_preview_limit',
    ),
)
TRANSITION_PAYLOAD_REFERENCE_FIELD_SPECS = (
    (
        'files',
        'file_ref_count',
        'files_truncated',
        'file_ref_preview_limit',
    ),
    (
        'changed_files',
        'changed_file_ref_count',
        'changed_files_truncated',
        'changed_file_ref_preview_limit',
    ),
    (
        'final_changed_files',
        'final_changed_file_ref_count',
        'final_changed_files_truncated',
        'final_changed_file_ref_preview_limit',
    ),
    (
        'paths',
        'path_ref_count',
        'paths_truncated',
        'path_ref_preview_limit',
    ),
    (
        'inscription_refs',
        'inscription_ref_count',
        'inscription_refs_truncated',
        'inscription_ref_preview_limit',
    ),
)

# ============================================================================
# Public API
# ============================================================================


def compact_chronicle_row(row: Mapping[str, object]) -> dict[str, object]:
    """Return one context-bounded Chronicle row projection."""
    compacted = mapping_or_empty(row)
    _compact_reference_fields(compacted, TOP_LEVEL_REFERENCE_FIELD_SPECS)
    payload = compact_transition_payload_refs(compacted.get('payload'))
    if payload:
        compacted['payload'] = payload
    return compacted


def compact_transition_payload_refs(value: object) -> dict[str, object]:
    """Return one transition payload with bounded high-cardinality reference fields."""
    payload = mapping_or_empty(value)
    if not payload:
        return {}
    _compact_reference_fields(payload, TRANSITION_PAYLOAD_REFERENCE_FIELD_SPECS)
    return payload


def truncated_reference_field_count(row: Mapping[str, object]) -> int:
    """Return the number of compacted reference fields carried by one Chronicle row."""
    row_mapping = mapping_or_empty(row)
    count = _truncated_count(row_mapping, TOP_LEVEL_REFERENCE_FIELD_SPECS)
    payload = mapping_or_empty(row_mapping.get('payload'))
    if payload:
        count += _truncated_count(payload, TRANSITION_PAYLOAD_REFERENCE_FIELD_SPECS)
    return count


# ============================================================================
# Private Helpers
# ============================================================================


def _compact_ref_field(
    target: dict[str, object],
    *,
    spec: tuple[str, str, str, str],
    preview_limit: int,
) -> None:
    field, count_field, truncated_field, preview_limit_field = spec
    values = target.get(field)
    if not isinstance(values, list):
        return
    tokens = [str(item).strip() for item in values if isinstance(item, str) and str(item).strip()]
    if len(tokens) <= preview_limit:
        return
    target[field] = tokens[:preview_limit]
    target[count_field] = len(tokens)
    target[truncated_field] = True
    target[preview_limit_field] = preview_limit


def _truncated_count(
    target: Mapping[str, object],
    specs: tuple[tuple[str, str, str, str], ...],
) -> int:
    return sum(1 for _, _, truncated_field, _ in specs if bool(target.get(truncated_field)))


def _compact_reference_fields(
    target: dict[str, object],
    specs: tuple[tuple[str, str, str, str], ...],
    *,
    preview_limit: int = CHRONICLE_REF_PREVIEW_LIMIT,
) -> None:
    for spec in specs:
        _compact_ref_field(target, spec=spec, preview_limit=preview_limit)
