"""Documentation Version History semantic validation.

Responsibility: validate explicit ``## Version History`` tables in governed documentation.
Usage: invoked by ``di-effect docs check quality version-history``.
Boundary: generic documentation version-history tables only; ADR/DEC decision ledgers are separate.
"""

# ============================================================================
# Imports
# ============================================================================

import re
from pathlib import Path
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Sequence
from typing import Tuple

from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.docs.quality.scan_runtime import selected_markdown_paths
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

VERSION_RE = re.compile(r'^\d+\.\d+$')
DATE_RE = re.compile(r'^\d{4}-\d{2}-\d{2}$')
SECTION_HEADING = '## Version History'
MIN_HEADER_CELLS = 3
MIN_DATA_CELLS = 3
MIN_TABLE_CELLS = 2
_VersionRow = NamedTuple(
    '_VersionRow',
    [('version', str), ('date', str), ('line_number', int)],
)

# ============================================================================
# Public API
# ============================================================================


def run(args: object) -> int:
    """Run semantic Version History validation over selected Markdown files."""
    root = repo_root()
    paths = selected_markdown_paths(getattr(args, 'paths', None), root=root)
    findings: List[str] = []
    for path in paths:
        findings.extend(version_history_findings(root, path))
    return emit_findings(
        'Version history',
        findings,
        success_detail='{} markdown file(s) scanned'.format(len(paths)),
        hint='Keep Version History tables newest-first with unique major.minor versions.',
    )


def version_history_findings(root: Path, path: Path) -> List[str]:
    """Return Version History findings for one Markdown file."""
    text = read_text(path, encoding='utf-8')
    rel = _format_path(root, path)
    findings: List[str] = []
    for section_start in _section_start_indexes(text):
        rows, section_findings = _section_rows(rel, text, section_start)
        findings.extend(section_findings)
        if rows:
            findings.extend(_row_order_findings(rel, rows))
    return findings


# ============================================================================
# Private Helpers
# ============================================================================


def _section_start_indexes(text: str) -> List[int]:
    lines = text.splitlines()
    return [index for index, line in enumerate(lines) if line.strip() == SECTION_HEADING]


def _section_rows(rel: str, text: str, section_start: int) -> Tuple[List[_VersionRow], List[str]]:
    lines = text.splitlines()
    section_lines = _section_lines(lines, section_start)
    table_start = _version_table_start(section_lines)
    if table_start is None:
        return [], ['{}:{}: Version History table is missing'.format(rel, section_start + 1)]
    findings: List[str] = []
    rows: List[_VersionRow] = []
    header = _table_cells(section_lines[table_start][1])
    if len(header) < MIN_HEADER_CELLS or tuple(
        cell.lower() for cell in header[:MIN_TABLE_CELLS]
    ) != ('version', 'date'):
        findings.append(
            '{}:{}: Version History header must start with Version and Date'.format(
                rel,
                section_lines[table_start][0] + 1,
            )
        )
    for line_number, line in section_lines[table_start + 2 :]:
        if not line.startswith('|'):
            break
        cells = _table_cells(line)
        if _is_separator(cells):
            continue
        if len(cells) < MIN_DATA_CELLS:
            findings.append('{}:{}: malformed Version History row'.format(rel, line_number + 1))
            continue
        version = cells[0]
        date = cells[1]
        if not VERSION_RE.match(version):
            findings.append(
                '{}:{}: Version History version must use major.minor form'.format(
                    rel, line_number + 1
                )
            )
            continue
        if not DATE_RE.match(date):
            findings.append(
                '{}:{}: Version History date must use YYYY-MM-DD'.format(rel, line_number + 1)
            )
            continue
        rows.append(_VersionRow(version=version, date=date, line_number=line_number + 1))
    if not rows:
        findings.append(
            '{}:{}: Version History must contain at least one row'.format(rel, section_start + 1)
        )
    return rows, findings


def _section_lines(lines: Sequence[str], section_start: int) -> List[Tuple[int, str]]:
    section: List[Tuple[int, str]] = []
    for index in range(section_start + 1, len(lines)):
        line = lines[index]
        if line.startswith('## '):
            break
        section.append((index, line))
    return section


def _version_table_start(section_lines: Sequence[Tuple[int, str]]) -> Optional[int]:
    for index, (_line_number, line) in enumerate(section_lines):
        if not line.startswith('|'):
            continue
        cells = _table_cells(line)
        if (
            len(cells) >= MIN_TABLE_CELLS
            and cells[0].lower() == 'version'
            and cells[1].lower() == 'date'
        ):
            return index
    return None


def _row_order_findings(rel: str, rows: Sequence[_VersionRow]) -> List[str]:
    findings: List[str] = []
    seen = set()
    previous_version: Optional[Tuple[int, int]] = None
    previous_date: Optional[str] = None
    for row in rows:
        parsed = _parse_version(row.version)
        if row.version in seen:
            findings.append(
                '{}:{}: duplicate Version History row {}'.format(rel, row.line_number, row.version)
            )
        seen.add(row.version)
        if previous_version is not None and parsed > previous_version:
            findings.append(
                '{}:{}: Version History must list newest versions first; {} follows {}'.format(
                    rel,
                    row.line_number,
                    row.version,
                    '{}.{}'.format(previous_version[0], previous_version[1]),
                )
            )
        if previous_date is not None and row.date > previous_date:
            findings.append(
                '{}:{}: Version History dates must be newest first; {} follows {}'.format(
                    rel,
                    row.line_number,
                    row.date,
                    previous_date,
                )
            )
        previous_version = parsed
        previous_date = row.date
    return findings


def _table_cells(line: str) -> List[str]:
    return [cell.strip() for cell in line.strip().strip('|').split('|')]


def _is_separator(cells: Sequence[str]) -> bool:
    token = ''.join(cells).replace('-', '').replace(':', '').strip()
    return set(token) <= {' '}


def _parse_version(value: str) -> Tuple[int, int]:
    major, minor = value.split('.', 1)
    return int(major), int(minor)


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.resolve().relative_to(root.resolve()).as_posix()
    except ValueError:
        return path.as_posix()
