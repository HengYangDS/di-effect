"""Decision-record update runtime.

Responsibility: update one ADR/DEC semantic metadata slice and refresh derived decision artifacts.
Usage: invoked by ``di-effect docs decision update``.
Boundary: metadata, frontmatter, and latest ledger row only; decision prose edits remain manual.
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
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.docs.decisions.ledger_quality import is_generic_authority_delta
from di_effect_tooling.docs.decisions.ledger_quality import is_generic_ledger_evidence
from di_effect_tooling.docs.decisions.ledger_quality import is_underspecific_ledger_evidence
from di_effect_tooling.docs.decisions.ledger_references import ledger_evidence_reference_findings
from di_effect_tooling.docs.quality.decisions._decision_ledger import (
    decision_change_ledger_findings,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.artifacts import (
    sync_decision_artifacts,
)
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_FIELD_RE = re.compile(
    r'^-\s+\*\*(?P<name>[^*]+)\*\*:[ \t]*(?P<value>.*?)[ \t]*$',
    re.MULTILINE,
)
_HEADING_RE = re.compile(
    r'^#\s+(?P<id>(?P<kind>ADR|DEC)-\d{3}):\s+(?P<title>.+?)\s*$',
    re.MULTILINE,
)
_LEDGER_HEADING = '## Decision Change Ledger'
_LEDGER_ROW_RE = re.compile(r'^\|\s*[^|]+\|\s*[^|]+\|\s*[^|]+\|')
_LEDGER_TABLE_HEADER_ROWS = 2
_MIN_LEDGER_CELLS = 2
_VERSION_RE = re.compile(r'^\d+\.\d+$')
_DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
_CHANGE_CLASSES = frozenset({'Accepted', 'Amended', 'Clarified', 'Mechanized', 'Superseded'})
_RecordLocation = NamedTuple('_RecordLocation', [('path', Path), ('kind', str)])
_LedgerRow = NamedTuple('_LedgerRow', [('version', str), ('date', str)])

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Update one decision record and refresh generated decision artifacts."""
    root = repo_root()
    record_id = str(getattr(args, 'record_id', '') or '').strip().upper()
    findings: List[str] = []
    location = _locate_record(root, record_id)
    if location is None:
        return emit_findings('Decision update', ['unknown decision record: {}'.format(record_id)])
    text = read_text(location.path, encoding='utf-8')
    fields = _metadata_fields(text)
    from_version = _required_arg(args, 'from_version', '--from-version', record_id, findings)
    version = _required_arg(args, 'version', '--version', record_id, findings)
    change_date = _required_arg(args, 'change_date', '--change-date', record_id, findings)
    review_date = _required_arg(args, 'review_date', '--review-date', record_id, findings)
    change_class = _required_arg(args, 'change_class', '--change-class', record_id, findings)
    authority_delta = _required_arg(
        args,
        'authority_delta',
        '--authority-delta',
        record_id,
        findings,
    )
    evidence = _required_arg(args, 'evidence', '--evidence', record_id, findings)
    ledger_rows = _ledger_rows(text)
    findings.extend(
        _update_invariant_findings(
            record_id,
            fields,
            ledger_rows,
            from_version=from_version,
            version=version,
            change_date=change_date,
            review_date=review_date,
            change_class=change_class,
        )
    )
    findings.extend(
        _evidence_quality_findings(
            record_id,
            authority_delta,
            evidence,
            root=root,
            record_path=location.path,
            record_text=text,
        )
    )
    if _ledger_insert_index(text) is None:
        findings.append('{}: Decision Change Ledger table header is required'.format(record_id))
    if findings:
        return emit_findings('Decision update', findings)
    next_text = _replace_metadata_field(text, 'Decision Version', version)
    next_text = _replace_metadata_field(next_text, 'Decision Change Date', change_date)
    next_text = _replace_metadata_field(next_text, 'Record Review Date', review_date)
    next_text = _replace_frontmatter(next_text, location=location)
    next_text = _prepend_ledger_row(
        next_text,
        version=version,
        change_date=change_date,
        change_class=change_class,
        authority_delta=authority_delta,
        evidence=evidence,
    )
    generated_findings = decision_change_ledger_findings(
        _format_path(root, location.path),
        next_text,
        _metadata_fields(next_text),
        root=root,
        record_path=location.path,
    )
    if generated_findings:
        return emit_findings(
            'Decision update',
            [
                '{}: generated update would violate decision-ledger quality'.format(record_id),
                *generated_findings,
            ],
        )
    if bool(getattr(args, 'dry_run', False)):
        return emit_findings(
            'Decision update',
            [],
            success_detail='{} dry-run: {} {} -> {}'.format(
                record_id,
                _format_path(root, location.path),
                from_version,
                version,
            ),
        )
    if next_text != text:
        write_text(location.path, next_text, encoding='utf-8', newline='\n')
    if bool(getattr(args, 'refresh_derived', True)):
        sync_decision_artifacts()
    return emit_findings(
        'Decision update',
        [],
        success_detail='{} updated at {}'.format(record_id, _format_path(root, location.path)),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _locate_record(root: Path, record_id: str) -> Optional[_RecordLocation]:
    kind = record_id.split('-', 1)[0] if '-' in record_id else ''
    if kind not in {'ADR', 'DEC'}:
        return None
    base = root / ('docs/adr' if kind == 'ADR' else 'docs/dec')
    for folder in ('accepted', 'archive'):
        matches = sorted((base / folder).glob('{}-*.md'.format(record_id.lower())))
        if matches:
            return _RecordLocation(path=matches[0], kind=kind)
    return None


def _metadata_fields(text: str) -> Dict[str, str]:
    fields: Dict[str, str] = {}
    for match in _FIELD_RE.finditer(text):
        fields.setdefault(match.group('name').strip(), match.group('value').strip())
    return fields


def _required_arg(
    args: object,
    attr: str,
    option: str,
    record_id: str,
    findings: List[str],
) -> str:
    value = str(getattr(args, attr, '') or '').strip()
    if not value:
        findings.append('{}: {} is required for every decision update'.format(record_id, option))
    return value


def _update_invariant_findings(
    record_id: str,
    fields: Dict[str, str],
    ledger_rows: List[_LedgerRow],
    *,
    from_version: str,
    version: str,
    change_date: str,
    review_date: str,
    change_class: str,
) -> List[str]:
    findings: List[str] = []
    if version and not _VERSION_RE.match(version):
        findings.append('{}: --version must use major.minor form'.format(record_id))
    if change_date and not _DATE_RE.match(change_date):
        findings.append('{}: --change-date must use YYYY-MM-DD'.format(record_id))
    if review_date and not _DATE_RE.match(review_date):
        findings.append('{}: --review-date must use YYYY-MM-DD'.format(record_id))
    if (
        change_date
        and review_date
        and _DATE_RE.match(change_date)
        and _DATE_RE.match(review_date)
        and review_date < change_date
    ):
        findings.append(
            '{}: --review-date {} must not be earlier than --change-date {}'.format(
                record_id,
                review_date,
                change_date,
            )
        )
    if change_class and change_class not in _CHANGE_CLASSES:
        findings.append(
            '{}: --change-class {} is not allowed'.format(
                record_id,
                change_class,
            )
        )
    findings.extend(_source_version_findings(record_id, fields, from_version))
    findings.extend(_version_progress_findings(record_id, fields, ledger_rows, version))
    findings.extend(_change_date_progress_findings(record_id, fields, change_date))
    return findings


def _source_version_findings(
    record_id: str,
    fields: Dict[str, str],
    from_version: str,
) -> List[str]:
    if not from_version:
        return []
    findings: List[str] = []
    if not _VERSION_RE.match(from_version):
        findings.append('{}: --from-version must use major.minor form'.format(record_id))
        return findings
    current_version = fields.get('Decision Version', '')
    if not current_version:
        findings.append('{}: current Decision Version is required before update'.format(record_id))
        return findings
    if not _VERSION_RE.match(current_version):
        findings.append(
            '{}: current Decision Version {} must use major.minor form'.format(
                record_id,
                current_version,
            )
        )
        return findings
    if from_version != current_version:
        findings.append(
            '{}: --from-version {} must match current Decision Version {}'.format(
                record_id,
                from_version,
                current_version,
            )
        )
    return findings


def _version_progress_findings(
    record_id: str,
    fields: Dict[str, str],
    ledger_rows: List[_LedgerRow],
    version: str,
) -> List[str]:
    if not _VERSION_RE.match(version or ''):
        return []
    findings: List[str] = []
    current_version = fields.get('Decision Version', '')
    if _VERSION_RE.match(current_version) and _parse_version(version) <= _parse_version(
        current_version
    ):
        findings.append(
            '{}: --version {} must be greater than current Decision Version {}'.format(
                record_id,
                version,
                current_version,
            )
        )
    ledger_versions = {row.version for row in ledger_rows}
    if version in ledger_versions:
        findings.append(
            '{}: --version {} already exists in Decision Change Ledger'.format(record_id, version)
        )
    return findings


def _change_date_progress_findings(
    record_id: str,
    fields: Dict[str, str],
    change_date: str,
) -> List[str]:
    current_date = fields.get('Decision Change Date', '')
    if not (_DATE_RE.match(change_date or '') and _DATE_RE.match(current_date)):
        return []
    if change_date >= current_date:
        return []
    return [
        '{}: --change-date {} must not be earlier than current Decision Change Date {}'.format(
            record_id,
            change_date,
            current_date,
        )
    ]


def _evidence_quality_findings(
    record_id: str,
    authority_delta: str,
    evidence: str,
    *,
    root: Path,
    record_path: Path,
    record_text: str,
) -> List[str]:
    findings: List[str] = []
    if authority_delta and is_generic_authority_delta(authority_delta):
        findings.append(
            '{}: --authority-delta must describe the concrete authority change'.format(record_id)
        )
    if evidence and is_generic_ledger_evidence(evidence):
        findings.append(
            '{}: --evidence must reference concrete body, spec, proof, or review evidence'.format(
                record_id
            )
        )
    elif evidence and is_underspecific_ledger_evidence(evidence):
        findings.append(
            '{}: --evidence must not point only at a broad record section'.format(record_id)
        )
    elif evidence:
        findings.extend(
            ledger_evidence_reference_findings(
                root=root,
                record_path=record_path,
                record_text=record_text,
                evidence=evidence,
                label='{}: --evidence'.format(record_id),
            )
        )
    return findings


def _replace_metadata_field(text: str, field: str, value: str) -> str:
    pattern = re.compile(r'^-\s+\*\*{}\*\*:[ \t]*.*$'.format(re.escape(field)), re.MULTILINE)
    replacement = '- **{}**: {}'.format(field, value)
    if pattern.search(text):
        return pattern.sub(replacement, text, count=1)
    heading_match = _HEADING_RE.search(text)
    if heading_match is None:
        return text
    insert_at = heading_match.end()
    return '{}\n{}'.format(text[:insert_at], replacement) + text[insert_at:]


def _frontmatter_scalar_fields(text: str) -> Dict[str, str]:
    fields: Dict[str, str] = {}
    for line in _frontmatter_lines(text):
        if line.startswith((' ', '\t')) or ':' not in line:
            continue
        name, value = line.split(':', 1)
        fields[name.strip().lower()] = _clean_frontmatter_scalar(value)
    return fields


def _frontmatter_lines(text: str) -> List[str]:
    if not text.startswith('---\n'):
        return []
    _start, remainder = text.split('---\n', 1)
    if '---\n' not in remainder:
        return []
    block, _body = remainder.split('---\n', 1)
    return block.splitlines()


def _frontmatter_block_lines(text: str, field: str) -> List[str]:
    lines = _frontmatter_lines(text)
    for index, line in enumerate(lines):
        if not _is_top_level_frontmatter_line(line):
            continue
        name, _value = line.split(':', 1)
        if name.strip().lower() != field:
            continue
        block = [_canonical_frontmatter_line(field, line)]
        for child in lines[index + 1 :]:
            if _is_top_level_frontmatter_line(child):
                break
            block.append(child)
        return block
    return []


def _is_top_level_frontmatter_line(line: str) -> bool:
    return bool(line.strip()) and not line.startswith((' ', '\t')) and ':' in line


def _canonical_frontmatter_line(field: str, line: str) -> str:
    _name, value = line.split(':', 1)
    return '{}:{}'.format(field, value)


def _clean_frontmatter_scalar(value: str) -> str:
    token = value.strip()
    if token in {'', "''", '""'}:
        return ''
    if (token.startswith("'") and token.endswith("'")) or (
        token.startswith('"') and token.endswith('"')
    ):
        return token[1:-1].strip()
    return token


def _replace_frontmatter(text: str, *, location: _RecordLocation) -> str:
    heading = _HEADING_RE.search(text)
    if heading is None:
        return text
    fields = _metadata_fields(text)
    frontmatter = _frontmatter_scalar_fields(text)
    title = heading.group('title')
    metadata_id = '{}-{}'.format(location.kind, location.path.stem.split('-', 1)[1])
    owner = frontmatter.get('owner') or 'architecture-committee'
    summary = frontmatter.get('summary') or title
    supersedes = fields.get('Supersedes', frontmatter.get('supersedes', ''))
    superseded_by = fields.get('Superseded By', frontmatter.get('superseded_by', ''))
    links_block = _frontmatter_block_lines(text, 'links') or ['links:']
    header = [
        '---',
        'id: {}'.format(metadata_id),
        'kind: {}'.format(location.kind),
        'status: {}'.format(fields.get('Status', frontmatter.get('status', '')).lower()),
        'owner: {}'.format(owner),
        'date: {}'.format(fields.get('Decision Date', frontmatter.get('date', ''))),
        'decision_version: {}'.format(
            fields.get('Decision Version', frontmatter.get('decision_version', ''))
        ),
        'decision_changed: {}'.format(
            fields.get('Decision Change Date', frontmatter.get('decision_changed', ''))
        ),
        'record_reviewed: {}'.format(
            fields.get('Record Review Date', frontmatter.get('record_reviewed', ''))
        ),
        'summary: {}'.format(_quote_yaml(summary)),
        _frontmatter_line('supersedes', supersedes),
        _frontmatter_line('superseded_by', superseded_by),
    ]
    header.extend(links_block)
    header.append('---')
    body = text
    if text.startswith('---\n'):
        _start, remainder = text.split('---\n', 1)
        _old, body = remainder.split('---\n', 1)
    return '\n'.join(header) + '\n\n' + body.lstrip('\n')


def _prepend_ledger_row(
    text: str,
    *,
    version: str,
    change_date: str,
    change_class: str,
    authority_delta: str,
    evidence: str,
) -> str:
    new_cells = [
        _escape_cell(version),
        _escape_cell(change_date),
        _escape_cell(change_class),
        _escape_cell(authority_delta),
        _escape_cell(evidence),
    ]
    lines = text.splitlines()
    table_range = _ledger_table_range(text)
    if table_range is None:
        return text
    table_start, table_end = table_range
    table_rows = [_table_cells(line) for line in lines[table_start:table_end]]
    if len(table_rows) < _LEDGER_TABLE_HEADER_ROWS:
        return text
    data_rows = [new_cells, *table_rows[_LEDGER_TABLE_HEADER_ROWS:]]
    widths = _ledger_table_widths([table_rows[0], *data_rows])
    rendered = [
        _render_table_row(table_rows[0], widths),
        _render_separator_row(widths),
        *[_render_table_row(row, widths) for row in data_rows],
    ]
    lines[table_start:table_end] = rendered
    return '\n'.join(lines).rstrip() + '\n'


def _ledger_insert_index(text: str) -> Optional[int]:
    table_range = _ledger_table_range(text)
    if table_range is None:
        return None
    return table_range[0] + _LEDGER_TABLE_HEADER_ROWS


def _ledger_table_range(text: str) -> Optional[Tuple[int, int]]:
    if _LEDGER_HEADING not in text:
        return None
    lines = text.splitlines()
    heading_index = lines.index(_LEDGER_HEADING)
    table_start: Optional[int] = None
    for index in range(heading_index + 1, len(lines)):
        line = lines[index]
        if line.startswith('## ') and index > heading_index + 1:
            break
        if not line.startswith('|'):
            if table_start is not None:
                return table_start, index
            continue
        if table_start is None:
            table_start = index
    if table_start is None:
        return None
    return table_start, len(lines)


def _ledger_rows(text: str) -> List[_LedgerRow]:
    if _LEDGER_HEADING not in text:
        return []
    lines = text.splitlines()
    heading_index = lines.index(_LEDGER_HEADING)
    rows: List[_LedgerRow] = []
    table_rows_seen = 0
    for index in range(heading_index + 1, len(lines)):
        line = lines[index]
        if line.startswith('## ') and index > heading_index + 1:
            break
        if not _LEDGER_ROW_RE.match(line):
            continue
        table_rows_seen += 1
        if table_rows_seen <= _LEDGER_TABLE_HEADER_ROWS:
            continue
        cells = _table_cells(line)
        if len(cells) >= _MIN_LEDGER_CELLS:
            rows.append(_LedgerRow(version=cells[0], date=cells[1]))
    return rows


def _table_cells(line: str) -> List[str]:
    return [cell.strip() for cell in line.strip().strip('|').split('|')]


def _parse_version(value: str) -> Tuple[int, int]:
    major, minor = value.split('.', 1)
    return int(major), int(minor)


def _quote_yaml(value: str) -> str:
    token = str(value or '').strip().replace("'", "''")
    return "'{}'".format(token)


def _frontmatter_line(field: str, value: str) -> str:
    token = str(value or '').strip()
    if not token:
        return '{}:'.format(field)
    return '{}: {}'.format(field, token)


def _escape_cell(value: str) -> str:
    return str(value or '').replace('|', '\\|')


def _ledger_table_widths(rows: List[List[str]]) -> List[int]:
    width = max((len(row) for row in rows), default=0)
    widths = [0] * width
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))
    return widths


def _render_table_row(cells: List[str], widths: List[int]) -> str:
    padded = [
        '{}{}'.format(cell, ' ' * max(0, widths[index] - len(cell)))
        for index, cell in enumerate(_pad_cells(cells, len(widths)))
    ]
    return '| {} |'.format(' | '.join(padded))


def _render_separator_row(widths: List[int]) -> str:
    cells = ['-' * max(3, width) for width in widths]
    return '| {} |'.format(' | '.join(cells))


def _pad_cells(cells: List[str], width: int) -> List[str]:
    if len(cells) >= width:
        return cells
    return [*cells, *[''] * (width - len(cells))]


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
