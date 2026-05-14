"""Decision-record semantic change ledger validation.

Responsibility: validate the ADR/DEC Decision Change Ledger table.
Usage: imported by decision-record metadata checks.
Boundary: ledger parsing only; record discovery and navigation checks live in sibling modules.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_tooling.docs.decisions.ledger.quality import authority_delta_findings
from di_effect_tooling.docs.decisions.ledger.quality import is_generic_ledger_evidence
from di_effect_tooling.docs.decisions.ledger.quality import is_underspecific_ledger_evidence
from di_effect_tooling.docs.decisions.ledger.references import ledger_evidence_reference_findings
from di_effect_tooling.docs.decisions.ledger.references import ledger_evidence_references

# ============================================================================
# Types and Constants
# ============================================================================

_VERSION_RE = re.compile(r'^\d+\.\d+$')
_LEDGER_ROW_RE = re.compile(
    r'^\|\s*(?P<version>\d+\.\d+)\s*\|\s*'
    r'(?P<date>\d{4}-\d{2}-\d{2})\s*\|\s*'
    r'(?P<change_class>[^|]+?)\s*\|\s*'
    r'(?P<authority_delta>[^|]+?)\s*\|\s*'
    r'(?P<evidence>[^|]+?)\s*\|'
)
_LEDGER_HEADING = '## Decision Change Ledger'
_DEPRECATED_LEDGER_HEADING = '## Version History'
_LEDGER_HEADER = ('version', 'date', 'change class', 'authority delta', 'evidence')
_CHANGE_CLASSES = {'Accepted', 'Amended', 'Clarified', 'Mechanized', 'Superseded'}
_BROAD_BODY_ANCHORS = {'context', 'decision', 'summary', 'evidence'}

# ============================================================================
# Public API
# ============================================================================


def decision_change_ledger_findings(
    rel: str,
    text: str,
    fields: Dict[str, str],
    *,
    root: Optional[Path] = None,
    record_path: Optional[Path] = None,
) -> List[str]:
    """Return semantic change-ledger findings for one decision record."""
    findings: List[str] = []
    decision_version = fields.get('Decision Version', '')
    decision_changed = fields.get('Decision Change Date', '')
    status = _normalize_status(fields.get('Status', ''))
    if decision_version and not _VERSION_RE.match(decision_version):
        findings.append('{}: Decision Version must use major.minor form'.format(rel))
    if _DEPRECATED_LEDGER_HEADING in text:
        findings.append('{}: Version History is deprecated; use Decision Change Ledger'.format(rel))

    rows = _ledger_rows(rel, text, findings, root=root, record_path=record_path)
    if not rows:
        findings.append(
            '{}: Decision Change Ledger must contain at least one version row'.format(rel)
        )
        return findings

    findings.extend(_latest_row_findings(rel, rows[0], decision_version, decision_changed, status))
    findings.extend(_ledger_order_findings(rel, rows))
    return findings


# ============================================================================
# Private Helpers
# ============================================================================


class _LedgerRow(NamedTuple):
    """Parsed semantic change ledger row."""

    version: str
    date: str
    change_class: str
    authority_delta: str
    evidence: str


def _latest_row_findings(
    rel: str,
    row: _LedgerRow,
    decision_version: str,
    decision_changed: str,
    status: str,
) -> List[str]:
    findings: List[str] = []
    if decision_version and row.version != decision_version:
        findings.append(
            '{}: Decision Version {} does not match Decision Change Ledger latest row {}'.format(
                rel,
                decision_version,
                row.version,
            )
        )
    if decision_changed and row.date != decision_changed:
        findings.append(
            '{}: Decision Change Date {} does not match Decision Change Ledger latest row date {}'.format(
                rel,
                decision_changed,
                row.date,
            )
        )
    if status == 'Superseded' and row.change_class != 'Superseded':
        findings.append('{}: superseded record latest ledger class must be Superseded'.format(rel))
    if status == 'Accepted' and row.change_class == 'Superseded':
        findings.append(
            '{}: accepted record latest ledger class must not be Superseded'.format(rel)
        )
    return findings


def _ledger_rows(
    rel: str,
    text: str,
    findings: List[str],
    *,
    root: Optional[Path],
    record_path: Optional[Path],
) -> List[_LedgerRow]:
    if _LEDGER_HEADING not in text:
        return []
    rows: List[_LedgerRow] = []
    header_checked = False
    for line in _ledger_table_lines(text):
        cells = _table_cells(line)
        if _is_header(cells):
            header_checked = True
            findings.extend(_header_findings(rel, cells))
            continue
        if _is_separator(cells):
            continue
        row = _parse_ledger_row(
            rel,
            text,
            line,
            cells,
            findings,
            root=root,
            record_path=record_path,
        )
        if row is not None:
            rows.append(row)
    if not header_checked:
        findings.append('{}: Decision Change Ledger header is missing'.format(rel))
    return rows


def _ledger_table_lines(text: str) -> List[str]:
    section = text.split(_LEDGER_HEADING, 1)[1]
    lines = []
    for line in section.splitlines():
        if line.startswith('## '):
            break
        if line.startswith('|'):
            lines.append(line)
    return lines


def _table_cells(line: str) -> List[str]:
    return [cell.strip() for cell in line.strip().strip('|').split('|')]


def _is_header(cells: Sequence[str]) -> bool:
    return bool(cells) and cells[0].lower() == 'version'


def _is_separator(cells: Sequence[str]) -> bool:
    token = ''.join(cells).replace('-', '').replace(':', '').strip()
    return set(token) <= {' '}


def _header_findings(rel: str, cells: Sequence[str]) -> List[str]:
    if tuple(cell.lower() for cell in cells[: len(_LEDGER_HEADER)]) == _LEDGER_HEADER:
        return []
    return ['{}: Decision Change Ledger header is not canonical'.format(rel)]


def _parse_ledger_row(
    rel: str,
    text: str,
    line: str,
    cells: Sequence[str],
    findings: List[str],
    *,
    root: Optional[Path],
    record_path: Optional[Path],
) -> Optional[_LedgerRow]:
    match = _LEDGER_ROW_RE.match(line)
    if match is None:
        if cells and cells[0].strip() and cells[0].strip()[0].isdigit():
            findings.append('{}: malformed Decision Change Ledger row'.format(rel))
        return None
    row = _LedgerRow(
        version=match.group('version'),
        date=match.group('date'),
        change_class=match.group('change_class').strip(),
        authority_delta=match.group('authority_delta').strip(),
        evidence=match.group('evidence').strip(),
    )
    findings.extend(_row_value_findings(rel, text, row, root=root, record_path=record_path))
    return row


def _row_value_findings(
    rel: str,
    text: str,
    row: _LedgerRow,
    *,
    root: Optional[Path],
    record_path: Optional[Path],
) -> List[str]:
    findings: List[str] = []
    if row.change_class not in _CHANGE_CLASSES:
        findings.append(
            '{}: Decision Change Ledger class {} is not allowed'.format(
                rel,
                row.change_class,
            )
        )
    findings.extend(
        authority_delta_findings(
            '{}: Decision Change Ledger'.format(rel),
            row.change_class,
            row.authority_delta,
        )
    )
    if not row.evidence:
        findings.append('{}: Decision Change Ledger evidence must be non-empty'.format(rel))
    elif is_generic_ledger_evidence(row.evidence):
        findings.append(
            '{}: Decision Change Ledger evidence must identify concrete body, spec, proof, '
            'registry, or review evidence'.format(rel)
        )
    elif is_underspecific_ledger_evidence(row.evidence):
        findings.append(
            '{}: Decision Change Ledger evidence must not point only at a broad record section'.format(
                rel
            )
        )
    elif root is not None and record_path is not None:
        findings.extend(
            ledger_evidence_reference_findings(
                root=root,
                record_path=record_path,
                record_text=text,
                evidence=row.evidence,
                label='{}: Decision Change Ledger evidence'.format(rel),
            )
        )
        findings.extend(
            _evidence_kind_findings(
                rel,
                row,
                ledger_evidence_references(
                    root=root,
                    record_path=record_path,
                    record_text=text,
                    evidence=row.evidence,
                    label='{}: Decision Change Ledger evidence'.format(rel),
                ),
            )
        )
    return findings


def _evidence_kind_findings(
    rel: str,
    row: _LedgerRow,
    references: Sequence[object],
) -> List[str]:
    kinds = {str(getattr(reference, 'kind', '') or '') for reference in references}
    if not kinds:
        return []
    if row.change_class == 'Accepted' and 'body-anchor' not in kinds:
        return [
            '{}: Accepted ledger evidence must include a decision-record body anchor'.format(rel)
        ]
    if row.change_class in {'Amended', 'Clarified'} and not kinds.intersection(
        {'body-anchor', 'repo-path-anchor', 'repo-path', 'openspec-spec-scenario'}
    ):
        return [
            '{}: {} ledger evidence must include a body, repo, or spec reference'.format(
                rel,
                row.change_class,
            )
        ]
    if row.change_class == 'Mechanized' and not kinds.difference({'body-anchor'}):
        anchors = {
            str(getattr(reference, 'anchor', '') or '').strip().lower() for reference in references
        }
        if anchors.difference(_BROAD_BODY_ANCHORS):
            return []
        return [
            '{}: Mechanized ledger evidence must include code, spec, proof, registry, generated-artifact, or specific body evidence'.format(
                rel
            )
        ]
    if row.change_class == 'Superseded' and not kinds.intersection(
        {'body-anchor', 'repo-path-anchor', 'registry-artifact'}
    ):
        return [
            '{}: Superseded ledger evidence must include supersession body or registry evidence'.format(
                rel
            )
        ]
    return []


def _ledger_order_findings(rel: str, rows: Sequence[_LedgerRow]) -> List[str]:
    findings: List[str] = []
    seen = set()
    previous_version: Optional[Tuple[int, int]] = None
    previous_date: Optional[str] = None
    for row in rows:
        parsed_version = _parse_version(row.version)
        if row.version in seen:
            findings.append('{}: duplicate Decision Change Ledger row {}'.format(rel, row.version))
        seen.add(row.version)
        findings.extend(_version_order_findings(rel, row, parsed_version, previous_version))
        findings.extend(_date_order_findings(rel, row.date, previous_date))
        previous_version = parsed_version
        previous_date = row.date
    return findings


def _version_order_findings(
    rel: str,
    row: _LedgerRow,
    parsed_version: Tuple[int, int],
    previous_version: Optional[Tuple[int, int]],
) -> List[str]:
    if previous_version is None or parsed_version <= previous_version:
        return []
    return [
        '{}: Decision Change Ledger must list newest versions first; {} follows {}'.format(
            rel,
            row.version,
            '{}.{}'.format(previous_version[0], previous_version[1]),
        )
    ]


def _date_order_findings(
    rel: str,
    row_date: str,
    previous_date: Optional[str],
) -> List[str]:
    if previous_date is None or row_date <= previous_date:
        return []
    return [
        '{}: Decision Change Ledger dates must be newest first; {} follows {}'.format(
            rel,
            row_date,
            previous_date,
        )
    ]


def _parse_version(value: str) -> Tuple[int, int]:
    major, minor = value.split('.', 1)
    return int(major), int(minor)


def _normalize_status(value: str) -> str:
    token = str(value or '').strip().lower()
    if not token:
        return ''
    return token[:1].upper() + token[1:]
