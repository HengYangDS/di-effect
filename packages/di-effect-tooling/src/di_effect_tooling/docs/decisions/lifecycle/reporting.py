"""Decision-record closeout and trace reports.

Responsibility: expose read-only closeout and graph-trace reports for ADR/DEC governance.
Usage: invoked by ``di-effect docs decision report|trace``.
Boundary: reporting only; primary records and generated artifacts remain owned by their runtimes.
"""

# ============================================================================
# Imports
# ============================================================================

from collections import Counter
from pathlib import Path
from typing import Dict
from typing import List
from typing import NamedTuple
from typing import Sequence
from typing import Tuple

import di_effect_tooling.docs.quality.decisions.decision_automation.artifacts as decision_artifacts_runtime
import di_effect_tooling.docs.quality.decisions.decision_automation.graph as decision_graph_runtime
import di_effect_tooling.docs.quality.decisions.decision_automation.projections.coverage as decision_coverage_runtime
import di_effect_tooling.docs.quality.decisions.structural.conflicts as decision_conflicts_runtime
from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_report
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.docs.decisions.ledger.semantics import class_counts
from di_effect_tooling.docs.decisions.lifecycle._json_reports import write_optional_json_report
from di_effect_tooling.docs.decisions.lifecycle._review_support import DECISION_CLOSEOUT_GATES
from di_effect_tooling.docs.decisions.lifecycle._review_support import format_path
from di_effect_tooling.docs.quality.decisions.decision_automation.manifest import (
    DECISION_RECORD_MANIFEST_PATH,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.targets import (
    package_target_for_graph_target,
)
from di_effect_tooling.docs.quality.decisions.decision_automation.targets import (
    process_surface_for_graph_target,
)
from di_effect_tooling.docs.quality.decisions.record_family.registry import (
    DECISION_FAMILY_REGISTRY_PATH,
)
from di_effect_tooling.docs.quality.decisions.record_family.registry import decision_record_families
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_CLOSEOUT_TITLE = 'Decision Record Closeout Report'
_TRACE_TITLE = 'Decision Record Trace'
_GOVERNANCE_DOCS = (
    Path('docs/guides/reference/decision-record-operating-model.md'),
    Path('docs/operations/decision-record-system-audit.md'),
    Path('docs/operations/decision-record-closeout-plan.md'),
    DECISION_FAMILY_REGISTRY_PATH,
    Path('docs/_generated/decision-changelog.md'),
    Path('docs/_generated/decision-coverage-matrix.md'),
    Path('docs/_generated/decision-graph.md'),
    DECISION_RECORD_MANIFEST_PATH,
)
_EDGE_TYPE_ORDER = (
    'supersession',
    'decision-reference',
    'implementation',
    'command',
    'spec',
    'evidence',
    'registry',
)
_COMMAND_EDGE_TYPE = 'command'
_OPENSPEC_SPEC_CAPABILITY_PARTS = 3
_OPENSPEC_CHANGE_CAPABILITY_PARTS = 4

# ============================================================================
# Public API
# ============================================================================


def run_report(args: object) -> int:
    """Emit a read-only ADR/DEC closeout report."""
    root = repo_root()
    records = decision_artifacts_runtime.decision_graph_records(root=root)
    primary_records = decision_artifacts_runtime.decision_records(root=root)
    edges = decision_graph_runtime.decision_graph_edges(root, records)
    events = decision_artifacts_runtime.decision_ledger_events(root=root)
    artifact_updates, artifact_findings = decision_artifacts_runtime.plan_decision_artifact_updates(
        root=root
    )
    conflict_findings = decision_conflicts_runtime.decision_conflict_findings(root)
    failed = bool(artifact_updates or artifact_findings or conflict_findings)
    write_optional_json_report(
        root,
        getattr(args, 'report_json', None),
        _closeout_json_payload(
            root,
            records,
            primary_records,
            edges,
            events,
            artifact_updates,
            artifact_findings,
            conflict_findings,
            failed=failed,
        ),
    )
    emit_structured_check_report(
        _CLOSEOUT_TITLE,
        _closeout_sections(
            root,
            records,
            primary_records,
            edges,
            events,
            artifact_updates,
            artifact_findings,
            conflict_findings,
        ),
        level='error' if failed else 'info',
        report_type='decision_closeout_report',
    )
    return 1 if failed else 0


def run_trace(args: object) -> int:
    """Emit a filtered trace over the derived ADR/DEC decision graph."""
    root = repo_root()
    filters, filter_findings = _trace_filters(args)
    records = decision_artifacts_runtime.decision_graph_records(root=root)
    edges = decision_graph_runtime.decision_graph_edges(root, records)
    matches = [edge for edge in edges if _edge_matches(edge, filters)]
    failed = bool(filter_findings or not matches)
    write_optional_json_report(
        root,
        getattr(args, 'report_json', None),
        _trace_json_payload(filters, matches, filter_findings, failed=failed),
    )
    emit_structured_check_report(
        _TRACE_TITLE,
        _trace_sections(filters, matches, filter_findings),
        level='error' if failed else 'info',
        report_type='decision_trace_report',
    )
    return 1 if failed else 0


# ============================================================================
# Private Helpers
# ============================================================================


class _TraceFilters(NamedTuple):
    record: str
    package: str
    surface: str
    command: str
    openspec_capability: str
    edge_type: str
    target_contains: str
    group_by: str
    limit: int


def _closeout_sections(
    root: Path,
    records: Sequence[decision_graph_runtime.DecisionGraphRecord],
    primary_records: Sequence[decision_artifacts_runtime.DecisionRecord],
    edges: Sequence[decision_graph_runtime.DecisionGraphEdge],
    events: Sequence[decision_artifacts_runtime.DecisionLedgerEvent],
    artifact_updates: Sequence[object],
    artifact_findings: Sequence[str],
    conflict_findings: Sequence[str],
) -> List[dict]:
    coverage_rows = decision_coverage_runtime.decision_coverage_rows(root, primary_records, edges)
    sections = [
        section_payload(
            'Summary',
            rows=[
                (
                    'Status',
                    'ready' if not artifact_updates and not artifact_findings else 'blocked',
                ),
                ('Primary Records', len(records)),
                ('Graph Edges', len(edges)),
                ('Ledger Events', len(events)),
                ('Generated Artifact Drift', len(artifact_updates)),
                ('Artifact Findings', len(artifact_findings)),
                ('Structural Conflicts', len(conflict_findings)),
            ],
        ),
        section_payload('Families', rows=_family_rows(root, records)),
        section_payload('Edge Types', rows=_edge_type_rows(edges)),
        section_payload('Ledger Classes', rows=_ledger_class_rows(events)),
        section_payload('Impact Categories', rows=_impact_category_rows(events)),
        section_payload('Evidence Types', rows=_evidence_type_rows(events)),
        section_payload('Coverage', rows=_coverage_rows(coverage_rows)),
        section_payload('Latest Ledger Events', bullets=_latest_ledger_event_bullets(root, events)),
        section_payload('Generated Artifacts', bullets=_artifact_bullets(root, artifact_updates)),
        section_payload('Governance Documents', bullets=_governance_document_bullets(root)),
        section_payload('Closeout Gates', bullets=list(DECISION_CLOSEOUT_GATES)),
    ]
    if artifact_findings:
        sections.insert(4, section_payload('Artifact Findings', bullets=list(artifact_findings)))
    if conflict_findings:
        sections.insert(4, section_payload('Structural Conflicts', bullets=list(conflict_findings)))
    return sections


def _closeout_json_payload(
    root: Path,
    records: Sequence[decision_graph_runtime.DecisionGraphRecord],
    primary_records: Sequence[decision_artifacts_runtime.DecisionRecord],
    edges: Sequence[decision_graph_runtime.DecisionGraphEdge],
    events: Sequence[decision_artifacts_runtime.DecisionLedgerEvent],
    artifact_updates: Sequence[object],
    artifact_findings: Sequence[str],
    conflict_findings: Sequence[str],
    *,
    failed: bool,
) -> Dict[str, object]:
    coverage_rows = decision_coverage_runtime.decision_coverage_rows(root, primary_records, edges)
    return {
        'schema_version': 1,
        'report_type': 'decision_closeout_report',
        'status': 'blocked' if failed else 'ready',
        'primary_records': len(records),
        'graph_edges': len(edges),
        'ledger_events': len(events),
        'generated_artifact_drift': len(artifact_updates),
        'artifact_findings': list(artifact_findings),
        'structural_conflicts': list(conflict_findings),
        'families': dict(_family_rows(root, records)),
        'edge_types': dict(_edge_type_rows(edges)),
        'ledger_classes': dict(_ledger_class_rows(events)),
        'impact_categories': dict(_impact_category_rows(events)),
        'evidence_types': dict(_evidence_type_rows(events)),
        'coverage': dict(_coverage_rows(coverage_rows)),
        'generated_artifacts': [
            format_path(root, getattr(update, 'path', Path('unknown')))
            for update in artifact_updates
        ],
        'closeout_gates': list(DECISION_CLOSEOUT_GATES),
    }


def _trace_json_payload(
    filters: _TraceFilters,
    matches: Sequence[decision_graph_runtime.DecisionGraphEdge],
    filter_findings: Sequence[str],
    *,
    failed: bool,
) -> Dict[str, object]:
    return {
        'schema_version': 1,
        'report_type': 'decision_trace_report',
        'status': 'blocked' if failed else 'matched',
        'matched_edges': len(matches),
        'displayed_edges': min(len(matches), filters.limit),
        'filters': _trace_filter_payload(filters),
        'findings': list(filter_findings)
        or ([] if matches else ['no matching decision graph edges']),
        'edges': [
            {
                'edge_type': edge.edge_type,
                'source': edge.source,
                'target': edge.target,
                'role': edge.role,
                'impact': decision_graph_runtime.decision_graph_edge_impact(edge),
            }
            for edge in matches[: filters.limit]
        ],
    }


def _trace_filter_payload(filters: _TraceFilters) -> Dict[str, object]:
    return {
        'record': filters.record,
        'package': filters.package,
        'surface': filters.surface,
        'command': filters.command,
        'openspec_capability': filters.openspec_capability,
        'edge_type': filters.edge_type,
        'target_contains': filters.target_contains,
        'group_by': filters.group_by,
        'limit': filters.limit,
    }


def _trace_sections(
    filters: _TraceFilters,
    matches: Sequence[decision_graph_runtime.DecisionGraphEdge],
    filter_findings: Sequence[str],
) -> List[dict]:
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', 'matched' if matches and not filter_findings else 'blocked'),
                ('Matched Edges', len(matches)),
                ('Displayed Edges', min(len(matches), filters.limit)),
            ],
        ),
        section_payload('Filters', rows=_filter_rows(filters)),
    ]
    if filter_findings:
        sections.append(section_payload('Filter Findings', bullets=list(filter_findings)))
    sections.extend(_trace_lens_sections(filters, matches))
    sections.append(section_payload('Edges', body=_edge_lines(matches, limit=filters.limit)))
    return sections


def _family_rows(
    root: Path,
    records: Sequence[decision_graph_runtime.DecisionGraphRecord],
) -> List[Tuple[str, object]]:
    rows: List[Tuple[str, object]] = []
    for spec in decision_record_families(root):
        family = spec.metadata.prefix
        family_records = [record for record in records if record.record_id.startswith(family)]
        rows.extend(
            [
                (
                    f'{family} Accepted',
                    len([record for record in family_records if record.status == 'Accepted']),
                ),
                (
                    f'{family} Superseded',
                    len([record for record in family_records if record.status == 'Superseded']),
                ),
                (f'{family} Total', len(family_records)),
                (
                    f'{family} Latest Change',
                    max((record.decision_changed for record in family_records), default='-'),
                ),
            ]
        )
    return rows


def _edge_type_rows(
    edges: Sequence[decision_graph_runtime.DecisionGraphEdge],
) -> List[Tuple[str, object]]:
    counts = Counter(edge.edge_type for edge in edges)
    return [(edge_type, counts.get(edge_type, 0)) for edge_type in _EDGE_TYPE_ORDER]


def _ledger_class_rows(
    events: Sequence[decision_artifacts_runtime.DecisionLedgerEvent],
) -> List[Tuple[str, object]]:
    counts = class_counts(events)
    return [(change_class, counts.get(change_class, 0)) for change_class in sorted(counts)]


def _impact_category_rows(
    events: Sequence[decision_artifacts_runtime.DecisionLedgerEvent],
) -> List[Tuple[str, object]]:
    counts = Counter(event.impact_category for event in events)
    return [(category, counts.get(category, 0)) for category in sorted(counts)]


def _evidence_type_rows(
    events: Sequence[decision_artifacts_runtime.DecisionLedgerEvent],
) -> List[Tuple[str, object]]:
    counts: Counter = Counter()
    for event in events:
        for evidence_type in str(event.evidence_types or '').split(','):
            evidence_type_name = evidence_type.strip()
            if evidence_type_name and evidence_type_name != '-':
                counts[evidence_type_name] += 1
    return [(evidence_type, counts.get(evidence_type, 0)) for evidence_type in sorted(counts)]


def _coverage_rows(
    rows: Sequence[decision_coverage_runtime.DecisionCoverageRow],
) -> List[Tuple[str, object]]:
    counts = Counter(row.coverage for row in rows)
    return [(state, counts.get(state, 0)) for state in sorted(counts)]


def _latest_ledger_event_bullets(
    root: Path,
    events: Sequence[decision_artifacts_runtime.DecisionLedgerEvent],
) -> List[str]:
    if not events:
        return ['no decision ledger events']
    return [
        '{} {} {} {} at {}'.format(
            event.date,
            event.record_id,
            event.version,
            event.change_class,
            _format_path(root, event.path),
        )
        for event in events[:10]
    ]


def _artifact_bullets(root: Path, artifact_updates: Sequence[object]) -> List[str]:
    if not artifact_updates:
        return ['no generated decision artifact drift']
    return [
        '{}: generated decision artifact drift'.format(
            _format_path(root, getattr(update, 'path', Path('unknown')))
        )
        for update in artifact_updates
    ]


def _governance_document_bullets(root: Path) -> List[str]:
    bullets: List[str] = []
    for path in _GOVERNANCE_DOCS:
        state = 'present' if (root / path).is_file() else 'missing'
        bullets.append(f'{path.as_posix()}: {state}')
    return bullets


def _trace_filters(args: object) -> Tuple[_TraceFilters, List[str]]:
    findings: List[str] = []
    limit = _positive_int(getattr(args, 'limit', 100), findings=findings)
    group_by = str(getattr(args, 'group_by', '') or '').strip()
    if group_by and group_by not in {
        'package',
        'command',
        'openspec-capability',
        'surface',
        'record',
    }:
        findings.append(
            '--group-by must be package, command, openspec-capability, surface, or record'
        )
    return (
        _TraceFilters(
            record=_normalized_record_filter(getattr(args, 'record', None)),
            package=str(getattr(args, 'package', '') or '').strip(),
            surface=str(getattr(args, 'surface', '') or '').strip(),
            command=str(getattr(args, 'command', '') or '').strip(),
            openspec_capability=str(getattr(args, 'openspec_capability', '') or '').strip(),
            edge_type=str(getattr(args, 'edge_type', '') or '').strip(),
            target_contains=str(getattr(args, 'target_contains', '') or '').strip(),
            group_by=group_by,
            limit=limit,
        ),
        findings,
    )


def _positive_int(value: object, *, findings: List[str]) -> int:
    try:
        parsed = value if isinstance(value, int) else int(str(value).strip())
    except (TypeError, ValueError):
        findings.append('--limit must be a positive integer')
        return 100
    if parsed < 1:
        findings.append('--limit must be a positive integer')
        return 100
    return parsed


def _normalized_record_filter(value: object) -> str:
    text = str(value or '').strip().upper()
    if not text:
        return ''
    return text


def _edge_matches(
    edge: decision_graph_runtime.DecisionGraphEdge,
    filters: _TraceFilters,
) -> bool:
    if filters.record and filters.record not in {edge.source, edge.target}:
        return False
    if filters.edge_type and edge.edge_type != filters.edge_type:
        return False
    if filters.package and not _package_matches(edge.target, filters.package):
        return False
    if filters.surface and not _surface_matches(edge.target, filters.surface):
        return False
    if filters.command and not _command_matches(edge, filters.command):
        return False
    if filters.openspec_capability and not _openspec_capability_matches(
        edge.target,
        filters.openspec_capability,
    ):
        return False
    return not (filters.target_contains and filters.target_contains not in edge.target)


def _package_matches(target: str, package_filter: str) -> bool:
    package = package_target_for_graph_target(target)
    return package_filter in {package, target} or target.startswith(
        package_filter.rstrip('/') + '/'
    )


def _surface_matches(target: str, surface_filter: str) -> bool:
    surface = process_surface_for_graph_target(target)
    return surface.lower() == surface_filter.lower()


def _command_matches(edge: decision_graph_runtime.DecisionGraphEdge, command_filter: str) -> bool:
    if edge.edge_type != _COMMAND_EDGE_TYPE:
        return False
    return command_filter in edge.target


def _openspec_capability_matches(target: str, capability_filter: str) -> bool:
    capability = _openspec_capability(target)
    return capability == capability_filter or capability_filter in target


def _filter_rows(filters: _TraceFilters) -> List[Tuple[str, object]]:
    rows: List[Tuple[str, object]] = []
    for label, value in (
        ('Record', filters.record),
        ('Package', filters.package),
        ('Surface', filters.surface),
        ('Command', filters.command),
        ('OpenSpec Capability', filters.openspec_capability),
        ('Edge Type', filters.edge_type),
        ('Target Contains', filters.target_contains),
        ('Group By', filters.group_by),
    ):
        if value:
            rows.append((label, value))
    if not rows:
        rows.append(('Scope', 'all graph edges'))
    rows.append(('Limit', filters.limit))
    return rows


def _edge_lines(
    edges: Sequence[decision_graph_runtime.DecisionGraphEdge],
    *,
    limit: int,
) -> List[str]:
    if not edges:
        return ['no matching decision graph edges']
    lines = ['edge_type | source | target | surface | role | impact']
    for edge in edges[:limit]:
        surface = process_surface_for_graph_target(edge.target)
        impact = decision_graph_runtime.decision_graph_edge_impact(edge)
        lines.append(
            f'{edge.edge_type} | {edge.source} | {edge.target} | {surface} | {edge.role} | {impact}'
        )
    if len(edges) > limit:
        lines.append(f'display limited to {limit} of {len(edges)} matching edges')
    return lines


def _trace_lens_sections(
    filters: _TraceFilters,
    matches: Sequence[decision_graph_runtime.DecisionGraphEdge],
) -> List[dict]:
    if not matches:
        return []
    sections = [
        section_payload('Package Lens', body=_lens_lines(matches, 'package')),
        section_payload('Command Lens', body=_lens_lines(matches, 'command')),
        section_payload(
            'OpenSpec Capability Lens', body=_lens_lines(matches, 'openspec-capability')
        ),
        section_payload('Process Surface Lens', body=_lens_lines(matches, 'surface')),
    ]
    if filters.group_by:
        sections.insert(
            0,
            section_payload(
                'Requested Grouping',
                body=_lens_lines(matches, filters.group_by),
            ),
        )
    return sections


def _lens_lines(
    edges: Sequence[decision_graph_runtime.DecisionGraphEdge],
    group_by: str,
) -> List[str]:
    grouped: Dict[str, List[decision_graph_runtime.DecisionGraphEdge]] = {}
    for edge in edges:
        key = _lens_key(edge, group_by)
        if not key:
            continue
        grouped.setdefault(key, []).append(edge)
    if not grouped:
        return ['no {} bindings in matching edges'.format(group_by)]
    lines = ['group | target_count | records']
    for key in sorted(grouped):
        group_edges = grouped[key]
        lines.append(
            '{} | {} | {}'.format(
                key,
                len({edge.target for edge in group_edges}),
                ', '.join(sorted({edge.source for edge in group_edges})),
            )
        )
    return lines


def _lens_key(edge: decision_graph_runtime.DecisionGraphEdge, group_by: str) -> str:
    if group_by == 'package':
        return package_target_for_graph_target(edge.target) or ''
    if group_by == 'command':
        return edge.target if edge.edge_type == _COMMAND_EDGE_TYPE else ''
    if group_by == 'openspec-capability':
        return _openspec_capability(edge.target)
    if group_by == 'surface':
        return process_surface_for_graph_target(edge.target)
    if group_by == 'record':
        return edge.source
    return ''


def _normalized_target_path(target: str) -> str:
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


def _openspec_capability(target: str) -> str:
    normalized = _normalized_target_path(target)
    parts = normalized.split('/')
    if (
        len(parts) >= _OPENSPEC_SPEC_CAPABILITY_PARTS
        and parts[0] == 'openspec'
        and parts[1] == 'specs'
    ):
        return parts[2]
    if (
        len(parts) >= _OPENSPEC_CHANGE_CAPABILITY_PARTS
        and parts[0] == 'openspec'
        and parts[1] == 'changes'
    ):
        return parts[-2] if parts[-1] == 'spec.md' else parts[2]
    return ''


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
