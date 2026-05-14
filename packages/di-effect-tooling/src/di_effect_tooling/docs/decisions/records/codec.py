"""Shared ADR/DEC decision-record parsing and rendering primitives.

Responsibility: provide the public semantic record layer used by decision authoring workflows.
Usage: import from decision authoring and quality runtimes that need canonical record mutation.
Boundary: primary ADR/DEC Markdown shape only; CLI binding and quality orchestration live elsewhere.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import Dict
from typing import Iterable
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.docs.quality.decisions.record_family.contract import (
    DECISION_RECORD_METADATA_SPECS,
)
from di_effect_tooling.docs.quality.decisions.record_family.model import DecisionRecordMetadataSpec

# ============================================================================
# Types and Constants
# ============================================================================

FIELD_RE = re.compile(
    r'^-\s+\*\*(?P<name>[^*]+)\*\*:[ \t]*(?P<value>.*?)[ \t]*$',
    re.MULTILINE,
)
HEADING_RE = re.compile(
    r'^#\s+(?P<id>(?P<kind>[A-Z]+)-\d{3}):\s+(?P<title>.+?)\s*$',
    re.MULTILINE,
)
DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
VERSION_RE = re.compile(r'^\d+\.\d+$')
LEDGER_HEADING = '## Decision Change Ledger'
LEDGER_TABLE_HEADER_ROWS = 2
MIN_LEDGER_CELLS = 2
LEGACY_LEDGER_CELLS = 5
CANONICAL_LEDGER_CELLS = 6
SLUG_TOKEN_RE = re.compile(r'[a-z0-9]+')

# ============================================================================
# Public API
# ============================================================================


class DecisionRecordLocation(NamedTuple):
    """Repository location for one primary decision record."""

    path: Path
    kind: str
    folder: str
    spec: DecisionRecordMetadataSpec


class LedgerRow(NamedTuple):
    """Parsed cells from a decision change ledger row."""

    version: str
    date: str
    change_class: str
    authority_delta: str
    impact: str
    evidence: str


# ============================================================================
# Private Helpers
# ============================================================================


class _DecisionRecordCodec:
    """Implementation backing the public ``DECISION_RECORDS`` facade."""

    DATE_RE = DATE_RE
    VERSION_RE = VERSION_RE

    def family_spec_for_prefix(self, prefix: str) -> Optional[DecisionRecordMetadataSpec]:
        return _family_spec_for_prefix(prefix)

    def normalize_record_id(self, value: str) -> str:
        return _normalize_record_id(value)

    def locate_record(self, root: Path, record_id: str) -> Optional[DecisionRecordLocation]:
        return _locate_record(root, record_id)

    def all_record_paths(self, root: Path, spec: DecisionRecordMetadataSpec) -> List[Path]:
        return _all_record_paths(root, spec)

    def next_record_id(self, root: Path, prefix: str) -> Optional[str]:
        return _next_record_id(root, prefix)

    def new_record_path(
        self,
        root: Path,
        *,
        record_id: str,
        title: str,
        accepted: bool = True,
    ) -> Optional[Path]:
        return _new_record_path(root, record_id=record_id, title=title, accepted=accepted)

    def read_record_text(self, location: DecisionRecordLocation) -> str:
        return _read_record_text(location)

    def metadata_fields(self, text: str) -> Dict[str, str]:
        return _metadata_fields(text)

    def replace_metadata_field(self, text: str, field: str, value: str) -> str:
        return _replace_metadata_field(text, field, value)

    def replace_metadata_record_ids(
        self,
        text: str,
        field: str,
        record_ids: Iterable[str],
    ) -> str:
        return _replace_metadata_record_ids(text, field, record_ids)

    def metadata_record_ids(self, value: str, prefix: str) -> List[str]:
        return _metadata_record_ids(value, prefix)

    def replace_frontmatter(self, text: str, *, location: DecisionRecordLocation) -> str:
        return _replace_frontmatter(text, location=location)

    def prepend_ledger_row(
        self,
        text: str,
        *,
        version: str,
        change_date: str,
        change_class: str,
        authority_delta: str,
        impact: str,
        evidence: str,
    ) -> str:
        return _prepend_ledger_row(
            text,
            version=version,
            change_date=change_date,
            change_class=change_class,
            authority_delta=authority_delta,
            impact=impact,
            evidence=evidence,
        )

    def ledger_rows(self, text: str) -> List[LedgerRow]:
        return _ledger_rows(text)

    def ledger_insert_index(self, text: str) -> Optional[int]:
        return _ledger_insert_index(text)

    def parse_version(self, value: str) -> Tuple[int, int]:
        return _parse_version(value)

    def format_path(self, root: Path, path: Path) -> str:
        return _format_path(root, path)


def _family_spec_for_prefix(prefix: str) -> Optional[DecisionRecordMetadataSpec]:
    """Return the configured decision-record family for ``prefix``."""
    normalized = str(prefix or '').strip().upper()
    for spec in DECISION_RECORD_METADATA_SPECS:
        if spec.prefix == normalized:
            return spec
    return None


def _normalize_record_id(value: str) -> str:
    """Return a canonical ``ADR-###`` or ``DEC-###`` record id token."""
    token = str(value or '').strip().upper()
    prefixes = '|'.join(re.escape(spec.prefix) for spec in DECISION_RECORD_METADATA_SPECS)
    match = re.match(rf'^({prefixes})[- ]?(\d{{1,4}})\b', token)
    if match is None:
        return token
    return f'{match.group(1)}-{match.group(2).zfill(3)}'


def _locate_record(root: Path, record_id: str) -> Optional[DecisionRecordLocation]:
    """Locate a primary ADR/DEC record in accepted or archive directories."""
    normalized = _normalize_record_id(record_id)
    kind = normalized.split('-', 1)[0] if '-' in normalized else ''
    spec = _family_spec_for_prefix(kind)
    if spec is None:
        return None
    for folder, directory in (('accepted', spec.accepted_root), ('archive', spec.archive_root)):
        matches = sorted((root / directory).glob(f'{normalized.lower()}-*.md'))
        if matches:
            return DecisionRecordLocation(
                path=matches[0],
                kind=kind,
                folder=folder,
                spec=spec,
            )
    return None


def _all_record_paths(root: Path, spec: DecisionRecordMetadataSpec) -> List[Path]:
    """Return all primary record paths for one family."""
    paths = list((root / spec.accepted_root).glob(f'{spec.prefix.lower()}-*.md'))
    paths.extend((root / spec.archive_root).glob(f'{spec.prefix.lower()}-*.md'))
    return sorted(path for path in paths if path.is_file())


def _next_record_id(root: Path, prefix: str) -> Optional[str]:
    """Return the next available record id for ``prefix``."""
    spec = _family_spec_for_prefix(prefix)
    if spec is None:
        return None
    highest = 0
    pattern = re.compile(rf'^{spec.prefix.lower()}-(\d{{3}})-')
    for path in _all_record_paths(root, spec):
        match = pattern.match(path.name)
        if match:
            highest = max(highest, int(match.group(1)))
    return f'{spec.prefix}-{str(highest + 1).zfill(3)}'


def _new_record_path(
    root: Path,
    *,
    record_id: str,
    title: str,
    accepted: bool = True,
) -> Optional[Path]:
    """Return the canonical path for a new primary decision record."""
    normalized = _normalize_record_id(record_id)
    kind = normalized.split('-', 1)[0] if '-' in normalized else ''
    spec = _family_spec_for_prefix(kind)
    if spec is None:
        return None
    directory = spec.accepted_root if accepted else spec.archive_root
    return root / directory / f'{normalized.lower()}-{_slugify(title)}.md'


def _slugify(value: str) -> str:
    """Return a stable lower-kebab slug for a decision title."""
    tokens = SLUG_TOKEN_RE.findall(str(value or '').lower())
    return '-'.join(tokens) or 'decision'


def _read_record_text(location: DecisionRecordLocation) -> str:
    """Read the Markdown text for one located record."""
    return read_text(location.path, encoding='utf-8')


def _write_record_text(location: DecisionRecordLocation, text: str) -> None:
    """Write one located record with canonical newline handling."""
    write_text(location.path, text, encoding='utf-8', newline='\n')


def _metadata_fields(text: str) -> Dict[str, str]:
    """Return first-seen body metadata fields from one decision record."""
    fields: Dict[str, str] = {}
    for match in FIELD_RE.finditer(text):
        fields.setdefault(match.group('name').strip(), match.group('value').strip())
    return fields


def _record_heading(text: str) -> Optional[Tuple[str, str, str]]:
    """Return ``(record_id, kind, title)`` from the canonical H1."""
    match = HEADING_RE.search(text)
    if match is None:
        return None
    return match.group('id'), match.group('kind'), match.group('title')


def _replace_metadata_field(text: str, field: str, value: str) -> str:
    """Replace or insert one body metadata field."""
    pattern = re.compile(rf'^-\s+\*\*{re.escape(field)}\*\*:[ \t]*.*$', re.MULTILINE)
    replacement = f'- **{field}**: {value}'
    if pattern.search(text):
        return pattern.sub(replacement, text, count=1)
    insert_at = _metadata_insert_index(text, field)
    if insert_at is None:
        heading_match = HEADING_RE.search(text)
        if heading_match is None:
            return text
        insert_at = heading_match.end()
        return f'{text[:insert_at]}\n{replacement}' + text[insert_at:]
    return f'{text[:insert_at]}{replacement}\n{text[insert_at:]}'


def _metadata_insert_index(text: str, field: str) -> Optional[int]:
    """Return the insertion offset for a missing body metadata field."""
    anchors = {
        'Supersedes': ('Scope', 'Reference map'),
        'Superseded By': ('Scope', 'Reference map'),
        'Record Review Date': ('Scope', 'Reference map'),
        'Reference map': (),
    }.get(field, ('Scope', 'Reference map'))
    for anchor in anchors:
        match = re.search(rf'^-\s+\*\*{re.escape(anchor)}\*\*:.*$', text, re.MULTILINE)
        if match:
            return match.start()
    return None


def _replace_metadata_record_ids(
    text: str,
    field: str,
    record_ids: Iterable[str],
) -> str:
    """Replace one metadata field with a canonical comma-separated record-id list."""
    values = sorted({_normalize_record_id(record_id) for record_id in record_ids if record_id})
    return _replace_metadata_field(text, field, ', '.join(values))


def _metadata_record_ids(value: str, prefix: str) -> List[str]:
    """Return normalized same-family record IDs from a body metadata value."""
    pattern = re.compile(rf'\b{prefix}[- ]?(\d{{3}})(?:-[a-z0-9-]+)?\b', re.IGNORECASE)
    return sorted({f'{prefix}-{match.group(1)}' for match in pattern.finditer(value)})


def _replace_frontmatter(text: str, *, location: DecisionRecordLocation) -> str:
    """Rewrite canonical decision frontmatter from body metadata and existing scalar values."""
    heading = HEADING_RE.search(text)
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
        f'id: {metadata_id}',
        f'kind: {location.kind}',
        'status: {}'.format(fields.get('Status', frontmatter.get('status', '')).lower()),
        f'owner: {owner}',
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
        f'summary: {_quote_yaml(summary)}',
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


def _frontmatter_scalar_fields(text: str) -> Dict[str, str]:
    """Return normalized top-level frontmatter scalar fields."""
    fields: Dict[str, str] = {}
    for line in _frontmatter_lines(text):
        if line.startswith((' ', '\t')) or ':' not in line:
            continue
        name, value = line.split(':', 1)
        fields[name.strip().lower()] = _clean_frontmatter_scalar(value)
    return fields


def _frontmatter_lines(text: str) -> List[str]:
    """Return raw frontmatter lines without surrounding delimiters."""
    if not text.startswith('---\n'):
        return []
    _start, remainder = text.split('---\n', 1)
    if '---\n' not in remainder:
        return []
    block, _body = remainder.split('---\n', 1)
    return block.splitlines()


def _frontmatter_block_lines(text: str, field: str) -> List[str]:
    """Return the raw frontmatter block for a top-level field."""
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


def _prepend_ledger_row(
    text: str,
    *,
    version: str,
    change_date: str,
    change_class: str,
    authority_delta: str,
    impact: str,
    evidence: str,
) -> str:
    """Prepend one canonical Decision Change Ledger row."""
    new_cells = [
        _escape_table_cell(version),
        _escape_table_cell(change_date),
        _escape_table_cell(change_class),
        _escape_table_cell(authority_delta),
        _escape_table_cell(impact),
        _escape_table_cell(evidence),
    ]
    lines = text.splitlines()
    table_range = _ledger_table_range(text)
    if table_range is None:
        return text
    table_start, table_end = table_range
    table_rows = [_table_cells(line) for line in lines[table_start:table_end]]
    if len(table_rows) < LEDGER_TABLE_HEADER_ROWS:
        return text
    data_rows = [new_cells, *table_rows[LEDGER_TABLE_HEADER_ROWS:]]
    widths = _ledger_table_widths([table_rows[0], *data_rows])
    rendered = [
        _render_table_row(table_rows[0], widths),
        _render_separator_row(widths),
        *[_render_table_row(row, widths) for row in data_rows],
    ]
    lines[table_start:table_end] = rendered
    return '\n'.join(lines).rstrip() + '\n'


def _ledger_rows(text: str) -> List[LedgerRow]:
    """Return parsed Decision Change Ledger rows."""
    table_range = _ledger_table_range(text)
    if table_range is None:
        return []
    lines = text.splitlines()
    rows: List[LedgerRow] = []
    for line in lines[table_range[0] + LEDGER_TABLE_HEADER_ROWS : table_range[1]]:
        if not line.startswith('|'):
            continue
        cells = _table_cells(line)
        if len(cells) >= MIN_LEDGER_CELLS and VERSION_RE.match(cells[0]):
            rows.append(_ledger_row_from_cells(cells))
    return rows


def _ledger_row_from_cells(cells: Sequence[str]) -> LedgerRow:
    """Return a typed ledger row from either legacy or canonical ledger cells."""
    if len(cells) >= CANONICAL_LEDGER_CELLS:
        return LedgerRow(
            version=cells[0],
            date=cells[1],
            change_class=cells[2],
            authority_delta=cells[3],
            impact=cells[4],
            evidence=cells[5],
        )
    padded = _pad_cells(list(cells), LEGACY_LEDGER_CELLS)
    return LedgerRow(
        version=padded[0],
        date=padded[1],
        change_class=padded[2],
        authority_delta=padded[3],
        impact='',
        evidence=padded[4],
    )


def _ledger_insert_index(text: str) -> Optional[int]:
    """Return the line index where a new ledger row would be inserted."""
    table_range = _ledger_table_range(text)
    if table_range is None:
        return None
    return table_range[0] + LEDGER_TABLE_HEADER_ROWS


def _ledger_table_range(text: str) -> Optional[Tuple[int, int]]:
    """Return ``(start, end)`` line indexes for the Decision Change Ledger table."""
    if LEDGER_HEADING not in text:
        return None
    lines = text.splitlines()
    heading_index = lines.index(LEDGER_HEADING)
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


def _table_cells(line: str) -> List[str]:
    """Return stripped cells from one Markdown table row."""
    return [cell.strip() for cell in line.strip().strip('|').split('|')]


def _parse_version(value: str) -> Tuple[int, int]:
    """Parse a ``major.minor`` decision version."""
    major, minor = value.split('.', 1)
    return int(major), int(minor)


def _next_minor_version(value: str) -> str:
    """Return the next minor version after ``value``."""
    major, minor = _parse_version(value)
    return f'{major}.{minor + 1}'


def _quote_yaml(value: str) -> str:
    """Render a single-quoted YAML scalar."""
    token = str(value or '').strip().replace("'", "''")
    return f"'{token}'"


def _frontmatter_line(field: str, value: str) -> str:
    """Render one top-level frontmatter scalar line."""
    token = str(value or '').strip()
    if not token:
        return f'{field}:'
    return f'{field}: {token}'


def _clean_frontmatter_scalar(value: str) -> str:
    """Normalize a YAML-like scalar for decision frontmatter comparison."""
    token = value.strip()
    if token in {'', "''", '""'}:
        return ''
    if (token.startswith("'") and token.endswith("'")) or (
        token.startswith('"') and token.endswith('"')
    ):
        return token[1:-1].strip()
    return token


def _is_top_level_frontmatter_line(line: str) -> bool:
    """Return whether ``line`` starts a top-level frontmatter field."""
    return bool(line.strip()) and not line.startswith((' ', '\t')) and ':' in line


def _canonical_frontmatter_line(field: str, line: str) -> str:
    """Normalize the casing of one top-level frontmatter field line."""
    _name, value = line.split(':', 1)
    return f'{field}:{value}'


def _escape_table_cell(value: str) -> str:
    """Escape a Markdown table cell."""
    return str(value or '').replace('|', '\\|')


def _ledger_table_widths(rows: Sequence[Sequence[str]]) -> List[int]:
    """Return canonical widths for a Markdown table."""
    width = max((len(row) for row in rows), default=0)
    widths = [0] * width
    for row in rows:
        for index, cell in enumerate(row):
            widths[index] = max(widths[index], len(cell))
    return widths


def _render_table_row(cells: Sequence[str], widths: Sequence[int]) -> str:
    """Render one padded Markdown table row."""
    padded = [
        '{}{}'.format(cell, ' ' * max(0, widths[index] - len(cell)))
        for index, cell in enumerate(_pad_cells(list(cells), len(widths)))
    ]
    return '| {} |'.format(' | '.join(padded))


def _render_separator_row(widths: Sequence[int]) -> str:
    """Render one Markdown table separator row."""
    cells = ['-' * max(3, width) for width in widths]
    return '| {} |'.format(' | '.join(cells))


def _pad_cells(cells: List[str], width: int) -> List[str]:
    """Pad a row to ``width`` cells."""
    if len(cells) >= width:
        return cells
    return [*cells, *[''] * (width - len(cells))]


def _format_path(root: Path, path: Path) -> str:
    """Format ``path`` relative to ``root`` when possible."""
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


# ============================================================================
# Module State
# ============================================================================

DECISION_RECORDS = _DecisionRecordCodec()
