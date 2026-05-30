"""Decision-record graph artifact rendering.

Responsibility: render the generated ADR/DEC knowledge graph from primary records and link tables.
Usage: imported by decision artifact planning.
Boundary: graph artifact only; index and dependency-map rendering stay in ``artifacts``.
"""

# ============================================================================
# Imports
# ============================================================================

from __future__ import annotations

import os
import re
from collections.abc import Sequence
from pathlib import Path
from re import Pattern
from typing import NamedTuple

from di_effect_stdlib.io.text import read_lines
from di_effect_stdlib.io.text import read_text
from di_effect_tooling.docs.decisions.records.codec import DECISION_RECORDS
from di_effect_tooling.docs.quality.decisions.decision_automation.targets import (
    PROCESS_SURFACE_ORDER,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.targets import (
    package_target_for_graph_target,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.targets import (
    process_surface_for_graph_target,
)
from di_effect_tooling.docs.quality.decisions.record_family.contract import (
    decision_record_metadata_specs,
)
from di_effect_tooling.docs.runtime.mdformat import format_strict_markdown_with_runtime_fallback
from di_effect_tooling.docs.runtime.mdformat import resolve_mdformat_config_path

# ============================================================================
# Types and Constants
# ============================================================================

DECISION_GRAPH_PATH = Path('docs/_generated/decision-graph.md')
_LINK_TARGET_RE = re.compile(r'\[[^\]]+\]\((?P<target>[^)]+)\)')
_EVIDENCE_PATH_RE = re.compile(
    r'(?P<target>(?:\.\.?/)?(?:\.config|docs|openspec|packages|rules|scripts|skills|tests|tools|var)/'
    r'[^\s|,)`]+)'
)
_COMMAND_REF_RE = re.compile(r'`(?P<command>di-effect(?:\s+[A-Za-z0-9_.:/@=-]+)+)`')
_NO_REFERENCES = '-'
_MIN_TABLE_COLUMN_WIDTH = 3
_IMPLEMENTATION_LINK_COLUMNS = 2
_EDGE_TYPE_ORDER = (
    'supersession',
    'decision-reference',
    'implementation',
    'command',
    'spec',
    'evidence',
    'registry',
)
_EDGE_TYPE_ROLES = {
    'supersession': 'Decision authority transfer between primary records',
    'decision-reference': 'Primary-record reference to another decision',
    'implementation': 'Decision-to-code or decision-to-tooling binding',
    'command': 'Decision-to-command surface binding',
    'spec': 'Decision evidence or consequence bound to OpenSpec',
    'evidence': 'Ledger evidence path supporting the decision record',
    'registry': 'DocOS registry projection for the decision record',
}

# ============================================================================
# Public API
# ============================================================================


class DecisionGraphRecord(NamedTuple):
    """Primary decision-record fields used to render the decision graph."""

    record_id: str
    status: str
    decision_changed: str
    path: Path
    text: str
    supersedes: str
    superseded_by: str


class DecisionGraphEdge(NamedTuple):
    """Typed edge in the generated decision-record graph."""

    edge_type: str
    source: str
    target: str
    role: str


def planned_graph_update(
    root: Path,
    records: Sequence[DecisionGraphRecord],
) -> tuple[_DecisionGraphUpdate | None, list[str]]:
    """Return the generated decision graph update without mutating the filesystem."""
    path = root / DECISION_GRAPH_PATH
    before = read_text(path, encoding='utf-8') if path.is_file() else ''
    after = _render_decision_graph(root, path, records)
    if after == before:
        return None, []
    return _DecisionGraphUpdate(path=path, before=before, after=after), []


def decision_graph_edges(
    root: Path,
    records: Sequence[DecisionGraphRecord],
) -> list[DecisionGraphEdge]:
    """Return graph edges derived from primary records and link registries."""
    implementation_links = _implementation_links_by_record(root)
    registered_decision_paths = _registered_decision_paths(root)
    edges: list[DecisionGraphEdge] = []
    for record in sorted(records, key=lambda item: item.record_id):
        evidence_paths = _evidence_paths(record.text)
        edges.extend(
            _record_edges(
                root,
                record,
                decision_references=_decision_references(record),
                command_refs=_command_refs(record.text),
                implementation_links=implementation_links.get(record.record_id, []),
                spec_refs=[path for path in evidence_paths if path.startswith('openspec/')],
                evidence_paths=evidence_paths,
                registered_decision_paths=registered_decision_paths,
            )
        )
    return sorted(edges, key=lambda item: (item.edge_type, item.source, item.target, item.role))


def decision_graph_edge_impact(edge: DecisionGraphEdge) -> str:
    """Return a reviewer-facing impact summary for one graph edge."""
    surface = process_surface_for_graph_target(edge.target)
    if edge.edge_type == 'implementation':
        return f'Changing this {surface} target requires review against {edge.source}.'
    if edge.edge_type == 'command':
        return f'Command behavior changes must preserve {edge.source} process authority.'
    if edge.edge_type == 'spec':
        return f'OpenSpec behavior changes must stay consistent with {edge.source}.'
    if edge.edge_type == 'evidence':
        return f'Evidence movement can stale the ledger support for {edge.source}.'
    if edge.edge_type == 'registry':
        return f'Registry projection must mirror {edge.source} metadata and status.'
    if edge.edge_type == 'supersession':
        return f'Authority movement must preserve the supersession edge for {edge.source}.'
    if edge.edge_type == 'decision-reference':
        return f'Related decision updates should review the dependency from {edge.source}.'
    return f'Graph edge changes require review against {edge.source}.'


# ============================================================================
# Private Helpers
# ============================================================================


class _DecisionGraphUpdate(NamedTuple):
    path: Path
    before: str
    after: str


def _render_decision_graph(
    root: Path,
    graph_path: Path,
    records: Sequence[DecisionGraphRecord],
) -> str:
    implementation_links = _implementation_links_by_record(root)
    edges = decision_graph_edges(root, records)
    changed_date = max((record.decision_changed for record in records), default='2026-05-14')
    lines = [
        '---',
        'Status: stable',
        f'Date: {changed_date}',
        '---',
        '',
        '# Decision Knowledge Graph',
        '',
        '- **Status**: Active',
        f'- **Last Updated**: {changed_date}',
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
    for record in sorted(records, key=lambda item: item.record_id):
        refs = _decision_references(record)
        commands = _command_refs(record.text)
        evidence_paths = _evidence_paths(record.text)
        spec_refs = [path for path in evidence_paths if path.startswith('openspec/')]
        record_implementation_links = implementation_links.get(record.record_id, [])
        rows.append(
            [
                _record_link(graph_path, record),
                record.status,
                _list_or_dash(_all_record_ids(record.supersedes)),
                _list_or_dash(_all_record_ids(record.superseded_by)),
                _list_or_dash(refs),
                _list_or_dash(commands),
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
                'Command Refs',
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
            '## Review Lenses',
            '',
            'Generated review lenses group the same graph edges by the questions reviewers ask most',
            'often: which authority family owns the record, which packages are bound, which process',
            'surfaces are constrained, and which supersession edges move authority.',
            '',
            '### Authority Lens',
            '',
        ]
    )
    lines.extend(_render_authority_lens(records))
    lines.extend(['', '### Package Lens', ''])
    lines.extend(_render_package_lens(edges))
    lines.extend(['', '### Process Surface Lens', ''])
    lines.extend(_render_process_surface_lens(edges))
    lines.extend(['', '### Supersession Lens', ''])
    lines.extend(_render_supersession_lens(edges))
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
    rendered = '\n'.join(lines)
    config_path = resolve_mdformat_config_path(root)
    return format_strict_markdown_with_runtime_fallback(
        graph_path,
        rendered,
        config_dir=config_path.parent if config_path is not None else None,
        config_path=config_path,
    )


def _record_edges(
    root: Path,
    record: DecisionGraphRecord,
    *,
    decision_references: Sequence[str],
    command_refs: Sequence[str],
    implementation_links: Sequence[str],
    spec_refs: Sequence[str],
    evidence_paths: Sequence[str],
    registered_decision_paths: Sequence[str],
) -> list[DecisionGraphEdge]:
    edges: list[DecisionGraphEdge] = []
    for target in _all_record_ids(record.supersedes):
        edges.append(
            DecisionGraphEdge('supersession', record.record_id, target, 'supersedes target')
        )
    for target in _all_record_ids(record.superseded_by):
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
    for target in command_refs:
        edges.append(
            DecisionGraphEdge('command', record.record_id, target, 'binds command surface')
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
                f'docs/_meta/registry.toml#{registry_path}',
                'projects DocOS decision metadata',
            )
        )
    return edges


def _render_authority_lens(records: Sequence[DecisionGraphRecord]) -> list[str]:
    rows = []
    for family in _record_families(records):
        family_records = [
            record for record in records if _record_family(record.record_id) == family
        ]
        accepted = len([record for record in family_records if record.status == 'Accepted'])
        superseded = len([record for record in family_records if record.status == 'Superseded'])
        latest = max((record.decision_changed for record in family_records), default='-')
        rows.append(
            [
                family,
                str(accepted),
                str(superseded),
                latest,
                _list_or_dash([record.record_id for record in family_records]),
            ]
        )
    return _markdown_table(
        ['Family', 'Accepted', 'Superseded', 'Latest Change', 'Records'],
        rows,
    )


def _render_package_lens(edges: Sequence[DecisionGraphEdge]) -> list[str]:
    packages: dict[str, list[DecisionGraphEdge]] = {}
    for edge in edges:
        package = package_target_for_graph_target(edge.target)
        if package is None:
            continue
        packages.setdefault(package, []).append(edge)
    rows = [
        [
            package,
            str(len(_unique_targets(package_edges))),
            _list_or_dash(_unique_sources(package_edges)),
        ]
        for package, package_edges in sorted(packages.items())
    ]
    return _markdown_table(['Package', 'Target Count', 'Governing Records'], rows)


def _render_process_surface_lens(edges: Sequence[DecisionGraphEdge]) -> list[str]:
    surfaces: dict[str, list[DecisionGraphEdge]] = {}
    for edge in edges:
        surface = process_surface_for_graph_target(edge.target)
        surfaces.setdefault(surface, []).append(edge)
    rows = [
        [
            surface,
            str(len(_unique_targets(surface_edges))),
            _list_or_dash(_unique_sources(surface_edges)),
        ]
        for surface in PROCESS_SURFACE_ORDER
        for surface_edges in [surfaces.get(surface, [])]
        if surface_edges
    ]
    return _markdown_table(['Surface', 'Target Count', 'Governing Records'], rows)


def _render_supersession_lens(edges: Sequence[DecisionGraphEdge]) -> list[str]:
    supersession_edges = [edge for edge in edges if edge.edge_type == 'supersession']
    rows = [
        [edge.source, edge.target, edge.role]
        for edge in sorted(supersession_edges, key=lambda item: (item.source, item.target))
    ]
    return _markdown_table(['Source', 'Target', 'Authority Movement'], rows)


def _render_edge_summary(edges: Sequence[DecisionGraphEdge]) -> list[str]:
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


def _render_edge_inventory(edges: Sequence[DecisionGraphEdge]) -> list[str]:
    rows = [
        [edge.edge_type, edge.source, edge.target, edge.role, decision_graph_edge_impact(edge)]
        for edge in sorted(edges, key=lambda item: (item.edge_type, item.source, item.target))
    ]
    return _markdown_table(['Edge Type', 'Source', 'Target', 'Role', 'Impact'], rows)


def _record_family(record_id: str) -> str:
    return record_id.split('-', 1)[0]


def _unique_sources(edges: Sequence[DecisionGraphEdge]) -> list[str]:
    return sorted({edge.source for edge in edges})


def _unique_targets(edges: Sequence[DecisionGraphEdge]) -> list[str]:
    return sorted({edge.target for edge in edges})


def _decision_references(record: DecisionGraphRecord) -> list[str]:
    references = _all_record_ids(record.text)
    return [reference for reference in references if reference != record.record_id]


def _all_record_ids(text: str) -> list[str]:
    seen = set()
    records: list[str] = []
    prefixes = '|'.join(re.escape(spec.prefix) for spec in decision_record_metadata_specs())
    if not prefixes:
        return records
    for match in re.finditer(rf'\b({prefixes})-(\d{{3}})\b', text, re.IGNORECASE):
        record_id = f'{match.group(1).upper()}-{match.group(2)}'
        if record_id in seen:
            continue
        seen.add(record_id)
        records.append(record_id)
    return sorted(records)


def _record_families(records: Sequence[DecisionGraphRecord]) -> tuple[str, ...]:
    configured = tuple(spec.prefix for spec in decision_record_metadata_specs())
    present = sorted({_record_family(record.record_id) for record in records})
    extras = tuple(family for family in present if family not in configured)
    return configured + extras


def _evidence_paths(text: str) -> list[str]:
    paths: list[str] = []
    seen = set()
    for evidence in _ledger_evidence_cells(text):
        for target in [
            *_LINK_TARGET_RE.findall(evidence),
            *_bare_evidence_paths(evidence),
        ]:
            clean = _clean_graph_target(target)
            if not clean or not _is_graph_path(clean) or clean in seen:
                continue
            seen.add(clean)
            paths.append(clean)
    return sorted(paths)


def _ledger_evidence_cells(text: str) -> tuple[str, ...]:
    return tuple(row.evidence for row in DECISION_RECORDS.ledger_rows(text))


def _command_refs(text: str) -> list[str]:
    commands: list[str] = []
    seen = set()
    for match in _COMMAND_REF_RE.finditer(text):
        command = ' '.join(match.group('command').split())
        if '...' in command:
            continue
        if command in seen:
            continue
        seen.add(command)
        commands.append(command)
    return sorted(commands)


def _bare_evidence_paths(text: str) -> list[str]:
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


def _implementation_links_by_record(root: Path) -> dict[str, list[str]]:
    links: dict[str, list[str]] = {}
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
    output: dict[str, list[str]],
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


def _registered_decision_paths(root: Path) -> list[str]:
    registry_path = root / 'docs/_meta/registry.toml'
    if not registry_path.is_file():
        return []
    paths: list[str] = []
    pending_path = ''
    for raw_line in read_lines(registry_path, encoding='utf-8'):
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


def _markdown_table(headers: Sequence[str], rows: Sequence[Sequence[str]]) -> list[str]:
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


def _section_lines(text: str, start: str, end: str) -> list[str]:
    if start not in text:
        return []
    section = text.split(start, 1)[1]
    if end in section:
        section = section.split(end, 1)[0]
    return section.splitlines()


def _table_cells(line: str) -> list[str]:
    if not line.startswith('|') or set(line.replace('|', '').strip()) <= {'-', ' ', ':'}:
        return []
    return [cell.strip() for cell in line.strip().strip('|').split('|')]


def _first_record_id(text: str, prefix: str) -> str | None:
    match = _record_id_re(prefix).search(text)
    if match is None:
        return None
    return f'{prefix}-{match.group(2)}'


def _record_link(from_path: Path, record: DecisionGraphRecord) -> str:
    target = os.path.relpath(record.path, from_path.parent).replace(os.sep, '/')
    return f'[{record.record_id}]({target})'


def _record_id_re(prefix: str) -> Pattern[str]:
    return re.compile(rf'\b({prefix})-(\d{{3}})\b', re.IGNORECASE)


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
