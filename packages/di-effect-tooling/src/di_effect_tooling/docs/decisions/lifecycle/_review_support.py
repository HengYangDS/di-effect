"""Shared support for decision-record review reports.

Responsibility: provide record views, target normalization, and gate names for ADR/DEC reports.
Usage: imported by lifecycle review and closeout report runtimes.
Boundary: pure support only; report execution stays in public lifecycle modules.
"""

# ============================================================================
# Imports
# ============================================================================

from datetime import date
from pathlib import Path
from typing import NamedTuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.decisions.records.codec import DECISION_RECORDS
from di_effect_tooling.docs.quality.decisions.record_family.registry import decision_record_families

# ============================================================================
# Types and Constants
# ============================================================================

DECISION_CLOSEOUT_GATES = (
    'di-effect docs decision refresh --check',
    'di-effect docs check quality adr-metadata',
    'di-effect docs check quality dec-metadata',
    'di-effect docs check quality decision-integrity',
    'di-effect docs check quality decision-conflicts',
    'di-effect docs check quality decision-artifacts',
    'di-effect docs check quality decision-family-symmetry',
    'di-effect docs check quality decision-boundary',
    'di-effect docs check quality decision-version-guard',
    'di-effect docs check quality adr-code-links',
    'di-effect docs check quality dec-code-links',
    'di-effect docs decision staleness --review-window-days 90',
    'di-effect docs decision drift --base-ref origin/dev --head-ref HEAD',
    'di-effect docs decision spot-check',
)
_RECORD_ID_PARTS = 2

# ============================================================================
# Definition Support
# ============================================================================


class _DecisionRecordView(NamedTuple):
    """Normalized view over one ADR/DEC primary record."""

    record_id: str
    title: str
    status: str
    decision_version: str
    decision_changed: str
    record_reviewed: str
    scope: str
    path: Path
    text: str


# ============================================================================
# Public API
# ============================================================================


def decision_record_views(root: Path) -> list[_DecisionRecordView]:
    """Return normalized ADR/DEC record views from primary record files."""
    records: list[_DecisionRecordView] = []
    for spec in decision_record_families(root):
        for path in DECISION_RECORDS.all_record_paths(root, spec.metadata):
            text = read_text(path, encoding='utf-8')
            fields = DECISION_RECORDS.metadata_fields(text)
            records.append(
                _DecisionRecordView(
                    record_id=record_id_from_path(path),
                    title=title_text(text),
                    status=fields.get('Status', ''),
                    decision_version=fields.get('Decision Version', ''),
                    decision_changed=fields.get('Decision Change Date', ''),
                    record_reviewed=fields.get('Record Review Date', ''),
                    scope=fields.get('Scope', ''),
                    path=path,
                    text=text,
                )
            )
    return sorted(records, key=lambda item: item.record_id)


def record_id_from_path(path: Path) -> str:
    """Return the canonical record id prefix from a decision-record path."""
    parts = path.name.split('-', 2)
    if len(parts) < _RECORD_ID_PARTS:
        return path.stem.upper()
    return f'{parts[0].upper()}-{parts[1]}'


def title_text(text: str) -> str:
    """Return the first markdown H1 title text."""
    for line in text.splitlines():
        if line.startswith('# '):
            return line[2:].strip()
    return ''


def date_from_text(value: str) -> date:
    """Parse a strict YYYY-MM-DD date."""
    year_text, month_text, day_text = value.split('-', 2)
    return date(int(year_text), int(month_text), int(day_text))


def positive_int(value: object, *, option: str, default: int, findings: list[str]) -> int:
    """Parse a positive integer option and append a report finding on invalid input."""
    try:
        parsed = value if isinstance(value, int) else int(str(value).strip())
    except (TypeError, ValueError):
        findings.append(f'{option} must be a positive integer')
        return default
    if parsed < 1:
        findings.append(f'{option} must be a positive integer')
        return default
    return parsed


def normalized_target_path(target: str) -> str:
    """Return a repository-local target path from a decision graph target."""
    normalized = str(target or '').strip().strip('<>').split('#', 1)[0]
    while normalized.startswith('../'):
        normalized = normalized[3:]
    if normalized.startswith('./'):
        normalized = normalized[2:]
    if normalized.startswith(
        (
            '.config/',
            'docs/',
            'openspec/',
            'packages/',
            'rules/',
            'scripts/',
            'skills/',
            'tests/',
            'tools/',
        )
    ):
        return normalized.rstrip('/')
    return ''


def record_id_from_text(text: str) -> str:
    """Return the first ADR/DEC id embedded in text."""
    for prefix in ('ADR', 'DEC'):
        marker = prefix + '-'
        index = text.find(marker)
        if index < 0:
            continue
        return text[index : index + 7]
    return ''


def format_path(root: Path, path: Path) -> str:
    """Render a path relative to the repository root when possible."""
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
