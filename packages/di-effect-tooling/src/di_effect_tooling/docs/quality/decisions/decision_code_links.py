"""Decision-record implementation-link registry consistency and derivation.

Responsibility: validate decision-to-implementation registries and derive reverse mappings.
Usage: imported by concrete ADR/DEC code-link quality command runtimes.
Boundary: registry parsing/rendering only; CLI wiring lives in docs.checks.commands.quality.
"""

# ============================================================================
# Imports
# ============================================================================

import os
import re
from pathlib import Path
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Optional
from typing import Pattern
from typing import Sequence
from typing import Set

from di_effect_stdlib.io.text import read_text
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.docs.quality.scan_runtime import emit_findings
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_LINK_RE = re.compile(r'\[[^\]]+\]\(([^)]+)\)')
_MIN_TABLE_CELLS = 2
_IMPACT_CELL_INDEX = 2
_MIN_TABLE_COLUMN_WIDTH = 3
_GENERIC_IMPACT_RE = re.compile(
    r'^Governs\s+(?P<record>[A-Z]+-\d{3})\s+implementation paths\.$',
    re.IGNORECASE,
)
_PLACEHOLDER_IMPACTS = {
    '',
    '-',
    'n/a',
    'na',
    'none',
    'placeholder',
    'tbd',
    'todo',
}

# ============================================================================
# Public API
# ============================================================================


class DecisionCodeLinkSpec(NamedTuple):
    """Concrete implementation-link registry rules for one decision-record family."""

    prefix: str
    registry_path: Path
    accepted_root: Path
    forward_heading: str
    reverse_heading: str
    reverse_path_label: str
    end_heading: str
    display_name: str


def run_decision_code_links(args: object, *, spec: DecisionCodeLinkSpec) -> int:
    """Run one decision-record implementation-link registry validation."""
    root = repo_root()
    registry_path = root / spec.registry_path
    findings: List[str] = []
    if not registry_path.is_file():
        return emit_findings(spec.display_name, ['{}: missing registry'.format(spec.registry_path)])
    text = read_text(registry_path, encoding='utf-8')
    accepted_ids = _accepted_record_ids(root, spec)
    forward = _parse_forward_rows(root, spec, registry_path, text, findings)
    findings.extend(_coverage_findings(spec, accepted_ids, forward))
    if bool(getattr(args, 'update_derived', False)):
        updated = _replace_reverse_section(root, spec, registry_path, text, forward)
        if updated is None:
            findings.append(
                '{}: reverse section must be bounded by "{}" and "{}"'.format(
                    spec.registry_path,
                    spec.reverse_heading,
                    spec.end_heading,
                )
            )
        if findings:
            return emit_findings(
                spec.display_name,
                findings,
                hint='Fix forward decision-to-implementation rows before updating the derived table.',
            )
        if updated is None:
            return emit_findings(
                spec.display_name,
                ['{}: failed to render derived reverse table'.format(spec.registry_path)],
            )
        if updated != text:
            write_text(registry_path, updated, encoding='utf-8', newline='\n')
        return emit_findings(
            spec.display_name,
            [],
            success_detail='{} {} row(s), {} derived implementation row(s) updated'.format(
                len(forward),
                spec.prefix,
                len(_reverse_from_forward(forward)),
            ),
        )

    reverse = _parse_reverse_rows(root, spec, registry_path, text, findings)
    findings.extend(_bidirectional_findings(spec, forward, reverse.rows))
    findings.extend(_derived_reverse_findings(spec, forward, reverse))
    return emit_findings(
        spec.display_name,
        findings,
        success_detail='{} {} row(s), {} implementation row(s) checked'.format(
            len(forward),
            spec.prefix,
            len(reverse.rows),
        ),
        hint='Update forward rows, then run the command with --update-derived.',
    )


# ============================================================================
# Private Helpers
# ============================================================================


class _ReverseRows(NamedTuple):
    rows: Dict[str, Set[str]]
    order: List[str]


def _parse_forward_rows(
    root: Path,
    spec: DecisionCodeLinkSpec,
    registry_path: Path,
    text: str,
    findings: List[str],
) -> Dict[str, Set[str]]:
    rows: Dict[str, Set[str]] = {}
    for line in _section_lines(text, spec.forward_heading, spec.reverse_heading):
        record_id, cell, impact = _forward_row_cells(line, spec.prefix)
        if record_id is None:
            continue
        if _is_placeholder_impact(impact, record_id):
            findings.append(
                '{}: forward row for {} must include concrete impact text'.format(
                    spec.registry_path,
                    record_id,
                )
            )
        paths = _registry_paths(root, spec, registry_path, cell, findings)
        rows[record_id] = paths
        if not paths:
            findings.append(
                '{}: forward row for {} has no paths'.format(
                    spec.registry_path,
                    record_id,
                )
            )
    return rows


def _parse_reverse_rows(
    root: Path,
    spec: DecisionCodeLinkSpec,
    registry_path: Path,
    text: str,
    findings: List[str],
) -> _ReverseRows:
    rows: Dict[str, Set[str]] = {}
    order: List[str] = []
    for line in _section_lines(text, spec.reverse_heading, spec.end_heading):
        cells = _table_cells(line)
        if len(cells) < _MIN_TABLE_CELLS:
            continue
        if cells[0].lower() in {'code path', 'implementation path'}:
            continue
        paths = _registry_paths(root, spec, registry_path, cells[0], findings)
        ids = set(_canonical_record_ids(cells[1], spec.prefix))
        if len(paths) > 1:
            findings.append(
                '{}: reverse row must contain exactly one path'.format(spec.registry_path)
            )
        for path in paths:
            if path in rows:
                findings.append(
                    '{}: duplicate reverse row for {}'.format(
                        spec.registry_path,
                        path,
                    )
                )
                rows[path].update(ids)
            else:
                rows[path] = set(ids)
                order.append(path)
        if not paths:
            findings.append('{}: reverse row has no path'.format(spec.registry_path))
        if not ids:
            findings.append(
                '{}: reverse row has no {} ids'.format(
                    spec.registry_path,
                    spec.prefix,
                )
            )
    return _ReverseRows(rows=rows, order=order)


def _registry_paths(
    root: Path,
    spec: DecisionCodeLinkSpec,
    registry_path: Path,
    cell: str,
    findings: List[str],
) -> Set[str]:
    paths: Set[str] = set()
    for target in _LINK_RE.findall(cell):
        if target.startswith('#') or '://' in target:
            continue
        clean_target = target.split('#', 1)[0]
        absolute = (registry_path.parent / clean_target).resolve()
        rel = _format_path(root, absolute)
        paths.add(rel)
        if not absolute.exists():
            findings.append(
                '{}: linked path does not exist: {}'.format(
                    spec.registry_path,
                    rel,
                )
            )
    return paths


def _section_lines(text: str, start: str, end: str) -> List[str]:
    if start not in text:
        return []
    section = text.split(start, 1)[1]
    if end in section:
        section = section.split(end, 1)[0]
    return section.splitlines()


def _forward_row_cells(line: str, prefix: str) -> tuple:
    cells = _table_cells(line)
    if len(cells) < _MIN_TABLE_CELLS:
        return None, '', ''
    record_id = _first_record_id(cells[0], prefix)
    if record_id is None:
        return None, '', ''
    impact = cells[_IMPACT_CELL_INDEX].strip() if len(cells) > _IMPACT_CELL_INDEX else ''
    return record_id, cells[1], impact


def _is_placeholder_impact(impact: str, record_id: str) -> bool:
    token = str(impact or '').strip()
    if token.lower() in _PLACEHOLDER_IMPACTS:
        return True
    match = _GENERIC_IMPACT_RE.match(token)
    if match is None:
        return False
    return match.group('record').upper() == record_id


def _table_cells(line: str) -> List[str]:
    if not line.startswith('|') or set(line.replace('|', '').strip()) <= {'-', ' ', ':'}:
        return []
    return [cell.strip() for cell in line.strip().strip('|').split('|')]


def _coverage_findings(
    spec: DecisionCodeLinkSpec,
    accepted_ids: Sequence[str],
    forward: Dict[str, Set[str]],
) -> List[str]:
    findings = []
    row_ids = set(forward)
    for record_id in accepted_ids:
        if record_id not in row_ids:
            findings.append(
                '{}: missing forward row for {}'.format(
                    spec.registry_path,
                    record_id,
                )
            )
    for record_id in sorted(row_ids.difference(accepted_ids)):
        findings.append(
            '{}: forward row references unknown {}'.format(
                spec.registry_path,
                record_id,
            )
        )
    return findings


def _bidirectional_findings(
    spec: DecisionCodeLinkSpec,
    forward: Dict[str, Set[str]],
    reverse: Dict[str, Set[str]],
) -> List[str]:
    findings: List[str] = []
    for record_id, paths in sorted(forward.items()):
        for path in sorted(paths):
            reverse_ids = reverse.get(path, set())
            if record_id not in reverse_ids:
                findings.append(
                    '{}: {} -> {} missing reverse entry'.format(
                        spec.registry_path,
                        record_id,
                        path,
                    )
                )
    for path, ids in sorted(reverse.items()):
        for record_id in sorted(ids):
            forward_paths = forward.get(record_id, set())
            if path not in forward_paths:
                findings.append(
                    '{}: {} -> {} missing reverse entry'.format(
                        spec.registry_path,
                        path,
                        record_id,
                    )
                )
    return findings


def _derived_reverse_findings(
    spec: DecisionCodeLinkSpec,
    forward: Dict[str, Set[str]],
    reverse: _ReverseRows,
) -> List[str]:
    expected = _reverse_from_forward(forward)
    expected_order = sorted(expected)
    findings: List[str] = []
    if reverse.order != expected_order:
        findings.append(
            '{}: reverse rows must be derived from forward rows in canonical path order; run '
            '`di-effect docs check quality {}-code-links --update-derived`'.format(
                spec.registry_path,
                spec.prefix.lower(),
            )
        )
    for path in expected_order:
        expected_ids = expected[path]
        actual_ids = reverse.rows.get(path, set())
        if actual_ids != expected_ids:
            findings.append(
                '{}: reverse row for {} must list {}'.format(
                    spec.registry_path,
                    path,
                    ', '.join(sorted(expected_ids)),
                )
            )
    for path in sorted(set(reverse.rows).difference(expected)):
        findings.append(
            '{}: reverse row for {} is not derived from a forward row'.format(
                spec.registry_path,
                path,
            )
        )
    return findings


def _replace_reverse_section(
    root: Path,
    spec: DecisionCodeLinkSpec,
    registry_path: Path,
    text: str,
    forward: Dict[str, Set[str]],
) -> Optional[str]:
    if spec.reverse_heading not in text:
        return None
    prefix, remainder = text.split(spec.reverse_heading, 1)
    if spec.end_heading not in remainder:
        return None
    _old_reverse, suffix = remainder.split(spec.end_heading, 1)
    reverse_section = _render_reverse_section(root, spec, registry_path, forward)
    return '{}\n\n{}\n\n{}{}'.format(
        prefix.rstrip(),
        reverse_section.rstrip(),
        spec.end_heading,
        suffix,
    )


def _render_reverse_section(
    root: Path,
    spec: DecisionCodeLinkSpec,
    registry_path: Path,
    forward: Dict[str, Set[str]],
) -> str:
    reverse = _reverse_from_forward(forward)
    lines = [
        spec.reverse_heading,
        '',
    ]
    rows = []
    for path in sorted(reverse):
        rows.append(
            [
                _path_link(root, registry_path, path),
                ', '.join(sorted(reverse[path])),
            ]
        )
    lines.extend(_markdown_table([spec.reverse_path_label, '{}s'.format(spec.prefix)], rows))
    return '\n'.join(lines) + '\n'


def _reverse_from_forward(forward: Dict[str, Set[str]]) -> Dict[str, Set[str]]:
    reverse: Dict[str, Set[str]] = {}
    for record_id, paths in forward.items():
        for path in paths:
            reverse.setdefault(path, set()).add(record_id)
    return reverse


def _path_link(root: Path, registry_path: Path, path: str) -> str:
    target = os.path.relpath(root / path, registry_path.parent)
    return '[`{}`]({})'.format(path, target.replace(os.sep, '/'))


def _markdown_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> List[str]:
    all_rows = [list(headers), *[list(row) for row in rows]]
    widths = [
        max(_MIN_TABLE_COLUMN_WIDTH, *(len(row[index]) for row in all_rows))
        for index in range(len(headers))
    ]
    lines = [
        _markdown_table_row(headers, widths),
        _markdown_table_row(['-' * width for width in widths], widths),
    ]
    for row in rows:
        lines.append(_markdown_table_row(row, widths))
    return lines


def _markdown_table_row(cells: Sequence[str], widths: Sequence[int]) -> str:
    padded = [str(cell).ljust(widths[index]) for index, cell in enumerate(cells)]
    return '| {} |'.format(' | '.join(padded))


def _accepted_record_ids(root: Path, spec: DecisionCodeLinkSpec) -> List[str]:
    filename_re = _filename_re(spec.prefix)
    return sorted(
        {
            '{}-{}'.format(spec.prefix, match.group(1))
            for match in (
                filename_re.match(path.name)
                for path in (root / spec.accepted_root).glob('{}-*.md'.format(spec.prefix.lower()))
            )
            if match is not None
        }
    )


def _canonical_record_ids(text: str, prefix: str) -> List[str]:
    return [
        '{}-{}'.format(prefix, match.group(1)) for match in _record_id_re(prefix).finditer(text)
    ]


def _first_record_id(text: str, prefix: str) -> Optional[str]:
    match = _record_id_re(prefix).search(text)
    if match is None:
        return None
    return '{}-{}'.format(prefix, match.group(1))


def _filename_re(prefix: str) -> Pattern[str]:
    return re.compile(r'{}-(\d{{3}})-[a-z0-9-]+\.md$'.format(prefix.lower()))


def _record_id_re(prefix: str) -> Pattern[str]:
    return re.compile(r'{}-(\d{{3}})'.format(prefix), re.IGNORECASE)


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
