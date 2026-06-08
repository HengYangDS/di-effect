"""Chronicle skill evidence parsing.

Responsibility: project bounded Chronicle rows into compact skill-discovery evidence text.
Usage: called by skill opportunity evidence mining for the approved Chronicle fact stream.
Boundary: structured row projection only; no filesystem reads or skill taxonomy classification.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path

from di_effect_tooling.runtime.shape import mapping_or_empty

# ============================================================================
# Types and Constants
# ============================================================================

CHRONICLE_SKILL_EVIDENCE_FILE = Path('var/system/chronicle.jsonl')
CHRONICLE_SKILL_EVIDENCE_TAIL_ROWS = 200
CHRONICLE_SKILL_EVIDENCE_TAIL_BYTES = 200_000
_CHRONICLE_TEXT_FIELDS = (
    'title',
    'goal',
    'scope',
    'reason',
    'message',
    'note',
    'notes',
    'detail',
    'summary',
    'next_action',
    'last_step',
    'result',
)
_CHRONICLE_PAYLOAD_TEXT_FIELDS = (
    'title',
    'goal',
    'scope',
    'reason',
    'message',
    'note',
    'notes',
    'detail',
    'summary',
    'next_action',
    'last_step',
    'rollback_hint',
    'blockers',
    'work_items',
    'in_progress',
)
_MAX_CHRONICLE_FIELD_CHARS = 300

# ============================================================================
# Public API
# ============================================================================


def is_chronicle_skill_evidence_file(rel_source: str) -> bool:
    """Return whether a repo-relative path is the approved Chronicle skill evidence file."""
    return rel_source == CHRONICLE_SKILL_EVIDENCE_FILE.as_posix()


def chronicle_skill_evidence_text_from_rows(
    rows: list[dict[str, object]],
) -> str:
    """Return compact text-bearing evidence from bounded Chronicle rows."""
    parts: list[str] = []
    for row in rows:
        _append_mapping_fields(parts, row, prefix='chronicle', fields=_CHRONICLE_TEXT_FIELDS)
        payload = mapping_or_empty(row.get('payload'))
        if payload:
            _append_mapping_fields(
                parts,
                payload,
                prefix='chronicle.payload',
                fields=_CHRONICLE_PAYLOAD_TEXT_FIELDS,
            )
        capsule = mapping_or_empty(payload.get('transition_capsule'))
        if capsule:
            _append_mapping_fields(
                parts,
                capsule,
                prefix='chronicle.payload.transition_capsule',
                fields=_CHRONICLE_PAYLOAD_TEXT_FIELDS,
            )
    return '\n'.join(parts)


# ============================================================================
# Private Helpers
# ============================================================================


def _append_mapping_fields(
    parts: list[str],
    mapping: Mapping[str, object],
    *,
    prefix: str,
    fields: tuple[str, ...],
) -> None:
    for field in fields:
        parts.extend(
            f'{prefix}.{field}: {_compact_field_text(value)}'
            for value in _field_text_values(mapping.get(field))
        )


def _field_text_values(value: object) -> tuple[str, ...]:
    if isinstance(value, str):
        token = value.strip()
        return (token,) if token else ()
    if isinstance(value, list):
        values = []
        for item in value:
            if not isinstance(item, str):
                continue
            token = item.strip()
            if token:
                values.append(token)
        return tuple(values)
    return ()


def _compact_field_text(value: str) -> str:
    text = ' '.join(str(value).split())
    if len(text) <= _MAX_CHRONICLE_FIELD_CHARS:
        return text
    return f'{text[: _MAX_CHRONICLE_FIELD_CHARS - 3]}...'
