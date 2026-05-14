"""Decision-record operational reports.

Responsibility: expose read-only closeout and graph-trace reports for ADR/DEC governance.
Usage: invoked by ``di-effect docs decision report|trace``.
Boundary: reporting only; primary records and generated artifacts remain owned by their runtimes.
"""

# ============================================================================
# Imports
# ============================================================================

from collections import Counter
from pathlib import Path
from typing import List
from typing import NamedTuple
from typing import Sequence
from typing import Tuple

import di_effect_tooling.docs.quality.decisions.decision_automation.artifacts as decision_artifacts_runtime
import di_effect_tooling.docs.quality.decisions.decision_automation.graph as decision_graph_runtime
from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_report
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.docs.quality.decisions.decision_automation.manifest import (
    DECISION_RECORD_MANIFEST_PATH,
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
    Path('docs/_generated/decision-graph.md'),
    DECISION_RECORD_MANIFEST_PATH,
)
_GATE_BUNDLE = (
    'di-effect docs decision refresh --check',
    'di-effect docs check quality adr-metadata',
    'di-effect docs check quality dec-metadata',
    'di-effect docs check quality decision-integrity',
    'di-effect docs check quality decision-artifacts',
    'di-effect docs check quality decision-family-symmetry',
    'di-effect docs check quality decision-boundary',
    'di-effect docs check quality decision-version-guard',
    'di-effect docs check quality adr-code-links',
    'di-effect docs check quality dec-code-links',
)
_EDGE_TYPE_ORDER = (
    'supersession',
    'decision-reference',
    'implementation',
    'spec',
    'evidence',
    'registry',
)

# ============================================================================
# Public API
# ============================================================================


def run_report(args: object) -> int:
    """Emit a read-only ADR/DEC closeout report."""
    del args
    root = repo_root()
    records = decision_artifacts_runtime.decision_graph_records(root=root)
    edges = decision_graph_runtime.decision_graph_edges(root, records)
    artifact_updates, artifact_findings = decision_artifacts_runtime.plan_decision_artifact_updates(
        root=root
    )
    failed = bool(artifact_updates or artifact_findings)
    emit_structured_check_report(
        _CLOSEOUT_TITLE,
        _closeout_sections(root, records, edges, artifact_updates, artifact_findings),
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
    edge_type: str
    target_contains: str
    limit: int


def _closeout_sections(
    root: Path,
    records: Sequence[decision_graph_runtime.DecisionGraphRecord],
    edges: Sequence[decision_graph_runtime.DecisionGraphEdge],
    artifact_updates: Sequence[object],
    artifact_findings: Sequence[str],
) -> List[dict]:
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
                ('Generated Artifact Drift', len(artifact_updates)),
                ('Artifact Findings', len(artifact_findings)),
            ],
        ),
        section_payload('Families', rows=_family_rows(root, records)),
        section_payload('Edge Types', rows=_edge_type_rows(edges)),
        section_payload('Generated Artifacts', bullets=_artifact_bullets(root, artifact_updates)),
        section_payload('Governance Documents', bullets=_governance_document_bullets(root)),
        section_payload('Closeout Gates', bullets=list(_GATE_BUNDLE)),
    ]
    if artifact_findings:
        sections.insert(4, section_payload('Artifact Findings', bullets=list(artifact_findings)))
    return sections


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
                    '{} Accepted'.format(family),
                    len([record for record in family_records if record.status == 'Accepted']),
                ),
                (
                    '{} Superseded'.format(family),
                    len([record for record in family_records if record.status == 'Superseded']),
                ),
                ('{} Total'.format(family), len(family_records)),
                (
                    '{} Latest Change'.format(family),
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
        bullets.append('{}: {}'.format(path.as_posix(), state))
    return bullets


def _trace_filters(args: object) -> Tuple[_TraceFilters, List[str]]:
    findings: List[str] = []
    limit = _positive_int(getattr(args, 'limit', 100), findings=findings)
    return (
        _TraceFilters(
            record=_normalized_record_filter(getattr(args, 'record', None)),
            package=str(getattr(args, 'package', '') or '').strip(),
            surface=str(getattr(args, 'surface', '') or '').strip(),
            edge_type=str(getattr(args, 'edge_type', '') or '').strip(),
            target_contains=str(getattr(args, 'target_contains', '') or '').strip(),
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
    return not (filters.target_contains and filters.target_contains not in edge.target)


def _package_matches(target: str, package_filter: str) -> bool:
    package = decision_graph_runtime.package_target_for_graph_target(target)
    return package_filter in {package, target} or target.startswith(
        package_filter.rstrip('/') + '/'
    )


def _surface_matches(target: str, surface_filter: str) -> bool:
    surface = decision_graph_runtime.process_surface_for_graph_target(target)
    return surface.lower() == surface_filter.lower()


def _filter_rows(filters: _TraceFilters) -> List[Tuple[str, object]]:
    rows: List[Tuple[str, object]] = []
    for label, value in (
        ('Record', filters.record),
        ('Package', filters.package),
        ('Surface', filters.surface),
        ('Edge Type', filters.edge_type),
        ('Target Contains', filters.target_contains),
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
    lines = ['edge_type | source | target | surface | role']
    for edge in edges[:limit]:
        lines.append(
            '{} | {} | {} | {} | {}'.format(
                edge.edge_type,
                edge.source,
                edge.target,
                decision_graph_runtime.process_surface_for_graph_target(edge.target),
                edge.role,
            )
        )
    if len(edges) > limit:
        lines.append('display limited to {} of {} matching edges'.format(limit, len(edges)))
    return lines


def _format_path(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()
