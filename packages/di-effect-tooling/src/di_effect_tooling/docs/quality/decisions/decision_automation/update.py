"""Decision-record update command runtime.

Responsibility: update one ADR/DEC semantic metadata slice and refresh derived decision artifacts.
Usage: invoked by ``di-effect docs check quality decision-update``.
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

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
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
_RecordLocation = NamedTuple('_RecordLocation', [('path', Path), ('kind', str)])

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
    version = _arg_or_field(args, 'version', fields, 'Decision Version')
    change_date = _arg_or_field(args, 'change_date', fields, 'Decision Change Date')
    review_date = _arg_or_field(args, 'review_date', fields, 'Record Review Date')
    change_class = str(getattr(args, 'change_class', '') or 'Clarified').strip()
    authority_delta = str(getattr(args, 'authority_delta', '') or 'Metadata refreshed.').strip()
    evidence = str(getattr(args, 'evidence', '') or 'decision-update CLI').strip()
    if not version:
        findings.append(
            '{}: --version is required when Decision Version is absent'.format(record_id)
        )
    if not change_date:
        findings.append(
            '{}: --change-date is required when Decision Change Date is absent'.format(record_id)
        )
    if not review_date:
        findings.append(
            '{}: --review-date is required when Record Review Date is absent'.format(record_id)
        )
    if findings:
        return emit_findings('Decision update', findings)
    next_text = _replace_metadata_field(text, 'Decision Version', version)
    next_text = _replace_metadata_field(next_text, 'Decision Change Date', change_date)
    next_text = _replace_metadata_field(next_text, 'Record Review Date', review_date)
    next_text = _replace_frontmatter(next_text, location=location)
    next_text = _replace_latest_ledger_row(
        next_text,
        version=version,
        change_date=change_date,
        change_class=change_class,
        authority_delta=authority_delta,
        evidence=evidence,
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


def _arg_or_field(args: object, attr: str, fields: Dict[str, str], field: str) -> str:
    value = str(getattr(args, attr, '') or '').strip()
    return value or fields.get(field, '')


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


def _replace_frontmatter(text: str, *, location: _RecordLocation) -> str:
    heading = _HEADING_RE.search(text)
    if heading is None:
        return text
    fields = _metadata_fields(text)
    title = heading.group('title')
    metadata_id = '{}-{}'.format(location.kind, location.path.stem.split('-', 1)[1])
    header = [
        '---',
        'id: {}'.format(metadata_id),
        'kind: {}'.format(location.kind),
        'status: {}'.format(fields.get('Status', '').lower()),
        'owner: architecture-committee',
        'date: {}'.format(fields.get('Decision Date', '')),
        'decision_version: {}'.format(fields.get('Decision Version', '')),
        'decision_changed: {}'.format(fields.get('Decision Change Date', '')),
        'record_reviewed: {}'.format(fields.get('Record Review Date', '')),
        'summary: {}'.format(_quote_yaml(title)),
        'supersedes: {}'.format(fields.get('Supersedes', '')),
        'superseded_by: {}'.format(fields.get('Superseded By', '')),
        'links:',
        '---',
    ]
    body = text
    if text.startswith('---\n'):
        _start, remainder = text.split('---\n', 1)
        _old, body = remainder.split('---\n', 1)
    return '\n'.join(header) + '\n' + body.lstrip('\n')


def _replace_latest_ledger_row(
    text: str,
    *,
    version: str,
    change_date: str,
    change_class: str,
    authority_delta: str,
    evidence: str,
) -> str:
    if _LEDGER_HEADING not in text:
        return text
    row = '| {} | {} | {} | {} | {} |'.format(
        _escape_cell(version),
        _escape_cell(change_date),
        _escape_cell(change_class),
        _escape_cell(authority_delta),
        _escape_cell(evidence),
    )
    lines = text.splitlines()
    heading_index = lines.index(_LEDGER_HEADING)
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
        lines[index] = row
        return '\n'.join(lines).rstrip() + '\n'
    lines.insert(heading_index + 1, row)
    return '\n'.join(lines).rstrip() + '\n'


def _quote_yaml(value: str) -> str:
    token = str(value or '').strip().replace("'", "''")
    return "'{}'".format(token)


def _escape_cell(value: str) -> str:
    return str(value or '').replace('|', '\\|')


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
