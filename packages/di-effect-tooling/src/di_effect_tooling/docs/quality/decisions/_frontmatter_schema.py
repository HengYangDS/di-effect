"""Decision-record frontmatter schema validation.

Responsibility: validate primary ADR/DEC machine-readable frontmatter.
Usage: called by the shared decision-record metadata checker.
Boundary: frontmatter parsing and body/frontmatter mirror checks only.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import Pattern
from typing import Sequence
from typing import Tuple

# ============================================================================
# Types and Constants
# ============================================================================

CANONICAL_DECISION_FRONTMATTER_FIELDS = (
    'id',
    'kind',
    'status',
    'owner',
    'date',
    'decision_version',
    'decision_changed',
    'record_reviewed',
    'summary',
    'supersedes',
    'superseded_by',
    'links',
)
CANONICAL_DECISION_FRONTMATTER_NONEMPTY_FIELDS = (
    'id',
    'kind',
    'status',
    'owner',
    'date',
    'decision_version',
    'decision_changed',
    'record_reviewed',
    'summary',
)
_DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
_FRONTMATTER_SPECIALIZED_FIELDS = (
    'id',
    'kind',
    'status',
    'date',
    'decision_version',
    'decision_changed',
    'record_reviewed',
)

# ============================================================================
# Public API
# ============================================================================


def decision_frontmatter_findings(
    *,
    rel: str,
    prefix: str,
    path: Path,
    text: str,
    fields: Dict[str, str],
    required_fields: Sequence[str],
    nonempty_fields: Sequence[str],
    allowed_fields: Sequence[str],
) -> List[str]:
    """Return frontmatter schema findings for one primary decision record."""
    frontmatter = decision_frontmatter_fields(text)
    frontmatter_names = _frontmatter_field_names(text)
    findings: List[str] = []
    findings.extend(
        _frontmatter_schema_findings(
            rel,
            frontmatter,
            frontmatter_names,
            required_fields=required_fields,
            nonempty_fields=nonempty_fields,
            allowed_fields=allowed_fields,
        )
    )
    findings.extend(
        _frontmatter_order_findings(
            rel,
            frontmatter_names,
            required_fields=required_fields,
            allowed_fields=allowed_fields,
        )
    )
    findings.extend(_frontmatter_spacing_findings(rel, text))
    expected_id = '{}-{}'.format(prefix, path.stem.split('-', 1)[1])
    declared_id = frontmatter.get('id', '')
    if declared_id != expected_id:
        findings.append('{}: frontmatter id must be {}'.format(rel, expected_id))
    declared_kind = frontmatter.get('kind', '')
    if declared_kind != prefix:
        findings.append('{}: frontmatter kind must be {}'.format(rel, prefix))
    findings.extend(_frontmatter_status_findings(rel, frontmatter, fields, required_fields))
    findings.extend(_frontmatter_decision_date_findings(rel, frontmatter, fields, required_fields))
    findings.extend(
        _frontmatter_decision_version_findings(rel, frontmatter, fields, required_fields)
    )
    findings.extend(
        _frontmatter_decision_changed_findings(rel, frontmatter, fields, required_fields)
    )
    findings.extend(
        _frontmatter_record_reviewed_findings(rel, frontmatter, fields, required_fields)
    )
    findings.extend(_frontmatter_supersession_findings(rel, prefix, frontmatter, fields))
    findings.extend(_frontmatter_deprecated_findings(rel, frontmatter))
    return findings


def decision_frontmatter_fields(text: str) -> Dict[str, str]:
    """Return normalized top-level decision frontmatter scalar fields."""
    return {
        name.strip().lower(): _clean_frontmatter_scalar(value)
        for name, value in _frontmatter_entries(text)
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _frontmatter_field_names(text: str) -> Tuple[str, ...]:
    return tuple(name.strip() for name, _value in _frontmatter_entries(text))


def _frontmatter_entries(text: str) -> List[Tuple[str, str]]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != '---':
        return []
    entries: List[Tuple[str, str]] = []
    for line in lines[1:]:
        if line.strip() == '---':
            break
        if line.startswith((' ', '\t')) or ':' not in line:
            continue
        name, value = line.split(':', 1)
        entries.append((name, value))
    return entries


def _clean_frontmatter_scalar(value: str) -> str:
    token = value.strip()
    if token in {'', "''", '""'}:
        return ''
    if (token.startswith("'") and token.endswith("'")) or (
        token.startswith('"') and token.endswith('"')
    ):
        return token[1:-1].strip()
    return token


def _frontmatter_schema_findings(
    rel: str,
    frontmatter: Dict[str, str],
    frontmatter_names: Sequence[str],
    *,
    required_fields: Sequence[str],
    nonempty_fields: Sequence[str],
    allowed_fields: Sequence[str],
) -> List[str]:
    findings: List[str] = []
    allowed_field_set = set(allowed_fields)
    for field in required_fields:
        if field in _FRONTMATTER_SPECIALIZED_FIELDS:
            continue
        if field not in frontmatter:
            findings.append('{}: frontmatter {} must be declared'.format(rel, field))
    for field in nonempty_fields:
        if field in _FRONTMATTER_SPECIALIZED_FIELDS:
            continue
        if field in frontmatter and not frontmatter.get(field, ''):
            findings.append('{}: frontmatter {} must be non-empty'.format(rel, field))
    for raw_name in frontmatter_names:
        field = raw_name.lower()
        if field not in allowed_field_set:
            findings.append('{}: frontmatter field {} is not allowed'.format(rel, raw_name))
        elif raw_name != field:
            findings.append(
                '{}: frontmatter field {} must be lowercase {}'.format(
                    rel,
                    raw_name,
                    field,
                )
            )
    return findings


def _frontmatter_order_findings(
    rel: str,
    frontmatter_names: Sequence[str],
    *,
    required_fields: Sequence[str],
    allowed_fields: Sequence[str],
) -> List[str]:
    observed = tuple(name.lower() for name in frontmatter_names)
    expected = tuple(allowed_fields)
    if set(required_fields) != set(allowed_fields):
        return []
    if set(observed) != set(expected):
        return []
    if observed == expected:
        return []
    return [
        '{}: frontmatter fields must appear in canonical order: {}'.format(
            rel,
            ', '.join(expected),
        )
    ]


def _frontmatter_spacing_findings(rel: str, text: str) -> List[str]:
    lines = text.splitlines()
    if not lines or lines[0].strip() != '---':
        return []
    closing_index = None
    for index, line in enumerate(lines[1:], start=1):
        if line.strip() == '---':
            closing_index = index
            break
    if closing_index is None:
        return []
    if (
        closing_index + 2 < len(lines)
        and lines[closing_index + 1] == ''
        and lines[closing_index + 2].startswith('# ')
    ):
        return []
    return ['{}: frontmatter block must be followed by one blank line before H1'.format(rel)]


def _frontmatter_status_findings(
    rel: str,
    frontmatter: Dict[str, str],
    fields: Dict[str, str],
    required_fields: Sequence[str],
) -> List[str]:
    if 'status' not in required_fields:
        return []
    declared_status = _normalize_status(frontmatter.get('status', ''))
    metadata_status = _normalize_status(fields.get('Status', ''))
    if not declared_status:
        return ['{}: frontmatter status must be declared'.format(rel)]
    if metadata_status and declared_status != metadata_status:
        return [
            '{}: frontmatter status {} does not match metadata Status {}'.format(
                rel,
                declared_status,
                metadata_status,
            )
        ]
    return []


def _frontmatter_decision_date_findings(
    rel: str,
    frontmatter: Dict[str, str],
    fields: Dict[str, str],
    required_fields: Sequence[str],
) -> List[str]:
    if 'date' not in required_fields:
        return []
    frontmatter_date = frontmatter.get('date', '')
    decision_date = fields.get('Decision Date', '')
    if not frontmatter_date:
        return ['{}: frontmatter date must be declared'.format(rel)]
    if not _DATE_RE.match(frontmatter_date):
        return ['{}: frontmatter date must use YYYY-MM-DD'.format(rel)]
    if decision_date and frontmatter_date != decision_date:
        return [
            '{}: frontmatter date {} does not match Decision Date {}'.format(
                rel,
                frontmatter_date,
                decision_date,
            )
        ]
    return []


def _frontmatter_decision_version_findings(
    rel: str,
    frontmatter: Dict[str, str],
    fields: Dict[str, str],
    required_fields: Sequence[str],
) -> List[str]:
    if 'decision_version' not in required_fields:
        return []
    declared_version = frontmatter.get('decision_version', '')
    decision_version = fields.get('Decision Version', '')
    if not declared_version:
        return ['{}: frontmatter decision_version must be declared'.format(rel)]
    if decision_version and declared_version != decision_version:
        return [
            '{}: frontmatter decision_version {} does not match metadata Decision Version {}'.format(
                rel,
                declared_version,
                decision_version,
            )
        ]
    return []


def _frontmatter_decision_changed_findings(
    rel: str,
    frontmatter: Dict[str, str],
    fields: Dict[str, str],
    required_fields: Sequence[str],
) -> List[str]:
    if 'decision_changed' not in required_fields:
        return []
    frontmatter_changed = frontmatter.get('decision_changed', '')
    decision_changed = fields.get('Decision Change Date', '')
    if not frontmatter_changed:
        return ['{}: frontmatter decision_changed must be declared'.format(rel)]
    if decision_changed and frontmatter_changed != decision_changed:
        return [
            '{}: frontmatter decision_changed {} does not match Decision Change Date {}'.format(
                rel,
                frontmatter_changed,
                decision_changed,
            )
        ]
    return []


def _frontmatter_record_reviewed_findings(
    rel: str,
    frontmatter: Dict[str, str],
    fields: Dict[str, str],
    required_fields: Sequence[str],
) -> List[str]:
    if 'record_reviewed' not in required_fields:
        return []
    frontmatter_reviewed = frontmatter.get('record_reviewed', '')
    record_reviewed = fields.get('Record Review Date', '')
    if not frontmatter_reviewed:
        return ['{}: frontmatter record_reviewed must be declared'.format(rel)]
    if record_reviewed and frontmatter_reviewed != record_reviewed:
        return [
            '{}: frontmatter record_reviewed {} does not match Record Review Date {}'.format(
                rel,
                frontmatter_reviewed,
                record_reviewed,
            )
        ]
    return []


def _frontmatter_supersession_findings(
    rel: str,
    prefix: str,
    frontmatter: Dict[str, str],
    fields: Dict[str, str],
) -> List[str]:
    findings: List[str] = []
    for frontmatter_field, metadata_field in (
        ('supersedes', 'Supersedes'),
        ('superseded_by', 'Superseded By'),
    ):
        frontmatter_ids = set(_canonical_record_ids(frontmatter.get(frontmatter_field, ''), prefix))
        metadata_ids = set(_canonical_record_ids(fields.get(metadata_field, ''), prefix))
        if frontmatter_ids == metadata_ids:
            continue
        findings.append(
            '{}: frontmatter {} must match metadata {}'.format(
                rel,
                frontmatter_field,
                metadata_field,
            )
        )
    return findings


def _frontmatter_deprecated_findings(rel: str, frontmatter: Dict[str, str]) -> List[str]:
    if 'updated' not in frontmatter:
        return []
    return ['{}: frontmatter updated is deprecated; use decision_changed'.format(rel)]


def _canonical_record_ids(text: str, prefix: str) -> List[str]:
    return [
        '{}-{}'.format(prefix, match.group(1)) for match in _record_id_re(prefix).finditer(text)
    ]


def _record_id_re(prefix: str) -> Pattern[str]:
    return re.compile(r'{}-(\d{{3}})'.format(prefix), re.IGNORECASE)


def _normalize_status(value: str) -> str:
    token = str(value or '').strip().lower()
    if not token:
        return ''
    return token[:1].upper() + token[1:]
