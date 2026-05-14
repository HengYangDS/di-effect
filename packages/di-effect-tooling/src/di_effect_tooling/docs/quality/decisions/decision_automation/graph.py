"""Decision-record graph artifact rendering.

Responsibility: render the generated ADR/DEC knowledge graph from primary records and link tables.
Usage: imported by decision artifact planning.
Boundary: graph artifact only; index and dependency-map rendering stay in ``artifacts``.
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
from typing import Tuple

from di_effect_stdlib.io.text import read_text

# ============================================================================
# Types and Constants
# ============================================================================

DECISION_GRAPH_PATH = Path('docs/_generated/decision-graph.md')
_LINK_TARGET_RE = re.compile(r'\[[^\]]+\]\((?P<target>[^)]+)\)')
_EVIDENCE_PATH_RE = re.compile(
    r'(?P<target>(?:\.\.?/)?(?:\.config|docs|openspec|packages|rules|scripts|skills|tests|tools|var)/'
    r'[^\s|,)`]+)'
)
_NO_REFERENCES = '-'
_MIN_TABLE_COLUMN_WIDTH = 3
_IMPLEMENTATION_LINK_COLUMNS = 2
_EDGE_TYPE_ORDER = (
    'supersession',
    'decision-reference',
    'implementation',
    'spec',
    'evidence',
    'registry',
)
_EDGE_TYPE_ROLES = {
    'supersession': 'Decision authority transfer between primary records',
    'decision-reference': 'Primary-record reference to another decision',
    'implementation': 'Decision-to-code or decision-to-tooling binding',
    'spec': 'Decision evidence or consequence bound to OpenSpec',
    'evidence': 'Ledger evidence path supporting the decision record',
    'registry': 'DocOS registry projection for the decision record',
}
DecisionGraphUpdate = NamedTuple(
    'DecisionGraphUpdate',
    [
        ('path', Path),
        ('before', str),
        ('after', str),
    ],
)
DecisionGraphRecord = NamedTuple(
    'DecisionGraphRecord',
    [
        ('record_id', str),
        ('status', str),
        ('decision_changed', str),
        ('path', Path),
        ('text', str),
        ('supersedes', str),
        ('superseded_by', str),
    ],
)
DecisionGraphEdge = NamedTuple(
    'DecisionGraphEdge',
    [
        ('edge_type', str),
        ('source', str),
        ('target', str),
        ('role', str),
    ],
)

# ============================================================================
# Public API
# ============================================================================


def planned_graph_update(
    root: Path,
    records: Sequence[DecisionGraphRecord],
) -> Tuple[Optional[DecisionGraphUpdate], List[str]]:
    """Return the generated decision graph update without mutating the filesystem."""
    path = root / DECISION_GRAPH_PATH
    before = read_text(path, encoding='utf-8') if path.is_file() else ''
    after = _render_decision_graph(root, path, records)
    if after == before:
        return None, []
    return DecisionGraphUpdate(path=path, before=before, after=after), []


# ============================================================================
# Private Helpers
# ============================================================================


def _render_decision_graph(
    root: Path,
    graph_path: Path,
    records: Sequence[DecisionGraphRecord],
) -> str:
    implementation_links = _implementation_links_by_record(root)
    registered_decision_paths = _registered_decision_paths(root)
    changed_date = max((record.decision_changed for record in records), default='2026-05-14')
    lines = [
        '---',
        'Status: stable',
        'Date: {}'.format(changed_date),
        '---',
        '',
        '# Decision Knowledge Graph',
        '',
        '- **Status**: Active',
        '- **Last Updated**: {}'.format(changed_date),
        '- **Scope**: ADR/DEC supersession, references, implementation links, specs, and evidence',
        '- **Reference map**: [Operating Model](../guides/reference/decision-record-operating-model.md)',
        '',
        'Generated projection from ADR/DEC primary records and implementation-link registries. Canonical',
        'authority remains in the primary decision records, code-link registries, OpenSpec specs, and',
        'DocOS registry.',
        '',
        '---',
        '',
        '## Graph',
        '',
    ]
    rows = []
    edges: List[DecisionGraphEdge] = []
    for record in sorted(records, key=lambda item: item.record_id):
        refs = _decision_references(record)
        evidence_paths = _evidence_paths(record.text)
        spec_refs = [path for path in evidence_paths if path.startswith('openspec/')]
        record_implementation_links = implementation_links.get(record.record_id, [])
        edges.extend(
            _record_edges(
                root,
                record,
                decision_references=refs,
                implementation_links=record_implementation_links,
                spec_refs=spec_refs,
                evidence_paths=evidence_paths,
                registered_decision_paths=registered_decision_paths,
            )
        )
        rows.append(
            [
                _record_link(graph_path, record),
                record.status,
                _list_or_dash(_record_id_tokens(record.supersedes)),
                _list_or_dash(_record_id_tokens(record.superseded_by)),
                _list_or_dash(refs),
                _list_or_dash(record_implementation_links),
                _list_or_dash(spec_refs),
                _list_or_dash(evidence_paths),
            ]
        )
    lines.extend(
        _markdown_table(
            [
                'Record',
                'Status',
                'Supersedes',
                'Superseded By',
                'Decision Refs',
                'Implementation Links',
                'Spec Refs',
                'Evidence Paths',
            ],
            rows,
        )
    )
    lines.extend(
        [
            '',
            '---',
            '',
            '## Edge Audit',
            '',
            'Generated edge audit by explicit relationship type. This section is diagnostic; primary',
            'authority remains in the source decision records, implementation-link registries, OpenSpec',
            'specs, and DocOS registry.',
            '',
            '### Edge Summary',
            '',
        ]
    )
    lines.extend(_render_edge_summary(edges))
    lines.extend(['', '### Edge Inventory', ''])
    lines.extend(_render_edge_inventory(edges))
    lines.extend(
        [
            '',
            '---',
            '',
            '## Maintenance',
            '',
            '- Regenerate this graph with `di-effect docs check quality decision-artifacts --update-derived`.',
            '- Keep README files as landing guides; generated record tables stay in index, map, link, and',
            '  graph artifacts.',
            '',
        ]
    )
    return '\n'.join(lines)


def _record_edges(
    root: Path,
    record: DecisionGraphRecord,
    *,
    decision_references: Sequence[str],
    implementation_links: Sequence[str],
    spec_refs: Sequence[str],
    evidence_paths: Sequence[str],
    registered_decision_paths: Sequence[str],
) -> List[DecisionGraphEdge]:
    edges: List[DecisionGraphEdge] = []
    for target in _record_id_tokens(record.supersedes):
        edges.append(
            DecisionGraphEdge('supersession', record.record_id, target, 'supersedes target')
        )
    for target in _record_id_tokens(record.superseded_by):
        edges.append(
            DecisionGraphEdge('supersession', record.record_id, target, 'superseded by target')
        )
    for target in decision_references:
        edges.append(
            DecisionGraphEdge(
                'decision-reference',
                record.record_id,
                target,
                'references another decision record',
            )
        )
    for target in implementation_links:
        edges.append(
            DecisionGraphEdge('implementation', record.record_id, target, 'binds implementation')
        )
    for target in spec_refs:
        edges.append(DecisionGraphEdge('spec', record.record_id, target, 'links OpenSpec truth'))
    for target in evidence_paths:
        edges.append(DecisionGraphEdge('evidence', record.record_id, target, 'supports ledger'))
    registry_path = _registry_path_for_record(root, record)
    if registry_path in registered_decision_paths:
        edges.append(
            DecisionGraphEdge(
                'registry',
                record.record_id,
                'docs/_meta/registry.toml#{}'.format(registry_path),
                'projects DocOS decision metadata',
            )
        )
    return edges


def _render_edge_summary(edges: Sequence[DecisionGraphEdge]) -> List[str]:
    counts = dict.fromkeys(_EDGE_TYPE_ORDER, 0)
    for edge in edges:
        counts[edge.edge_type] = counts.get(edge.edge_type, 0) + 1
    return _markdown_table(
        ['Edge Type', 'Count', 'Role'],
        [
            [edge_type, str(counts.get(edge_type, 0)), _EDGE_TYPE_ROLES.get(edge_type, '')]
            for edge_type in _EDGE_TYPE_ORDER
        ],
    )


def _render_edge_inventory(edges: Sequence[DecisionGraphEdge]) -> List[str]:
    rows = [
        [edge.edge_type, edge.source, edge.target, edge.role]
        for edge in sorted(edges, key=lambda item: (item.edge_type, item.source, item.target))
    ]
    return _markdown_table(['Edge Type', 'Source', 'Target', 'Role'], rows)


def _decision_references(record: DecisionGraphRecord) -> List[str]:
    references = _all_record_ids(record.text)
    return [reference for reference in references if reference != record.record_id]


def _all_record_ids(text: str) -> List[str]:
    seen = set()
    records: List[str] = []
    for match in re.finditer(r'\b(ADR|DEC)-(\d{3})\b', text, re.IGNORECASE):
        record_id = '{}-{}'.format(match.group(1).upper(), match.group(2))
        if record_id in seen:
            continue
        seen.add(record_id)
        records.append(record_id)
    return sorted(records)


def _record_id_tokens(value: str) -> List[str]:
    return _all_record_ids(value)


def _evidence_paths(text: str) -> List[str]:
    evidence_section = text.split('## Decision Change Ledger', 1)[-1]
    paths: List[str] = []
    seen = set()
    for target in [
        *_LINK_TARGET_RE.findall(evidence_section),
        *_bare_evidence_paths(evidence_section),
    ]:
        clean = _clean_graph_target(target)
        if not clean or not _is_graph_path(clean) or clean in seen:
            continue
        seen.add(clean)
        paths.append(clean)
    return sorted(paths)


def _bare_evidence_paths(text: str) -> List[str]:
    return [match.group('target') for match in _EVIDENCE_PATH_RE.finditer(text)]


def _clean_graph_target(target: str) -> str:
    clean = str(target or '').strip().strip('<>').rstrip('.,;')
    if clean.startswith(('../', './')):
        return clean
    return clean.split('#', 1)[0].split('::', 1)[0]


def _is_graph_path(target: str) -> bool:
    if target.startswith(('../', './')):
        return True
    return target.startswith(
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
            'var/',
        )
    )


def _implementation_links_by_record(root: Path) -> Dict[str, List[str]]:
    links: Dict[str, List[str]] = {}
    _collect_implementation_links(
        root,
        root / 'docs/adr/adr-code-links.md',
        start='## ADR to Code Mapping',
        end='## Code to ADR Mapping',
        prefix='ADR',
        output=links,
    )
    _collect_implementation_links(
        root,
        root / 'docs/dec/dec-code-links.md',
        start='## DEC to Implementation Mapping',
        end='## Implementation to DEC Mapping',
        prefix='DEC',
        output=links,
    )
    return links


def _collect_implementation_links(
    root: Path,
    registry_path: Path,
    *,
    start: str,
    end: str,
    prefix: str,
    output: Dict[str, List[str]],
) -> None:
    if not registry_path.is_file():
        return
    text = read_text(registry_path, encoding='utf-8')
    for line in _section_lines(text, start, end):
        cells = _table_cells(line)
        if len(cells) < _IMPLEMENTATION_LINK_COLUMNS:
            continue
        record_id = _first_record_id(cells[0], prefix)
        if record_id is None:
            continue
        output.setdefault(record_id, [])
        for target in _LINK_TARGET_RE.findall(cells[1]):
            if target.startswith('#'):
                continue
            rel = _format_path(root, (registry_path.parent / target).resolve())
            if rel not in output[record_id]:
                output[record_id].append(rel)


def _registered_decision_paths(root: Path) -> List[str]:
    registry_path = root / 'docs/_meta/registry.toml'
    if not registry_path.is_file():
        return []
    text = read_text(registry_path, encoding='utf-8')
    paths: List[str] = []
    pending_path = ''
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if line.startswith('path = '):
            pending_path = line.split('=', 1)[1].strip().strip('"')
            continue
        if line == 'type = "decision"' and pending_path:
            paths.append(pending_path)
            pending_path = ''
    return sorted(set(paths))


def _registry_path_for_record(root: Path, record: DecisionGraphRecord) -> str:
    try:
        return record.path.relative_to(root / 'docs').as_posix()
    except ValueError:
        return ''


def _list_or_dash(items: Sequence[str]) -> str:
    return ', '.join(items) if items else _NO_REFERENCES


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


def _section_lines(text: str, start: str, end: str) -> List[str]:
    if start not in text:
        return []
    section = text.split(start, 1)[1]
    if end in section:
        section = section.split(end, 1)[0]
    return section.splitlines()


def _table_cells(line: str) -> List[str]:
    if not line.startswith('|') or set(line.replace('|', '').strip()) <= {'-', ' ', ':'}:
        return []
    return [cell.strip() for cell in line.strip().strip('|').split('|')]


def _first_record_id(text: str, prefix: str) -> Optional[str]:
    match = _record_id_re(prefix).search(text)
    if match is None:
        return None
    return '{}-{}'.format(prefix, match.group(2))


def _record_link(from_path: Path, record: DecisionGraphRecord) -> str:
    target = os.path.relpath(record.path, from_path.parent).replace(os.sep, '/')
    return '[{}]({})'.format(record.record_id, target)


def _record_id_re(prefix: str) -> Pattern[str]:
    return re.compile(r'\b({})-(\d{{3}})\b'.format(prefix), re.IGNORECASE)


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
