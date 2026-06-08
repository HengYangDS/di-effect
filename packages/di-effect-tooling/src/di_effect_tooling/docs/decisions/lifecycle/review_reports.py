"""Decision-record post-closeout review reports.

Responsibility: expose staleness, drift, semantic spot-check, and local evidence-bundle reports.
Usage: invoked by ``di-effect docs decision staleness|drift|spot-check|evidence-bundle``.
Boundary: read-only review and local evidence output; closeout summary and trace stay in
``reporting``.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Sequence
from datetime import UTC
from datetime import date
from datetime import datetime
from pathlib import Path

from attrs import frozen

import di_effect_tooling.docs.quality.decisions.decision_automation.artifacts as decision_artifacts_runtime
import di_effect_tooling.docs.quality.decisions.decision_automation.graph as decision_graph_runtime
import di_effect_tooling.docs.quality.decisions.record_family.boundary as decision_boundary_runtime
from di_effect_stdlib.io.text import write_text
from di_effect_tooling.cli.reporting.checks.report import emit_structured_check_report
from di_effect_tooling.cli.reporting.presentation import section_payload
from di_effect_tooling.docs.decisions.lifecycle._evidence_bundle import evidence_bundle_json_payload
from di_effect_tooling.docs.decisions.lifecycle._evidence_bundle import evidence_bundle_output_path
from di_effect_tooling.docs.decisions.lifecycle._evidence_bundle import render_evidence_bundle
from di_effect_tooling.docs.decisions.lifecycle._json_reports import write_optional_json_report
from di_effect_tooling.docs.decisions.lifecycle._review_payloads import drift_json_payload
from di_effect_tooling.docs.decisions.lifecycle._review_payloads import spot_check_json_payload
from di_effect_tooling.docs.decisions.lifecycle._review_payloads import staleness_json_payload
from di_effect_tooling.docs.decisions.lifecycle._review_report_inputs import _DecisionRecordView
from di_effect_tooling.docs.decisions.lifecycle._review_report_inputs import date_from_text
from di_effect_tooling.docs.decisions.lifecycle._review_report_inputs import decision_record_views
from di_effect_tooling.docs.decisions.lifecycle._review_report_inputs import format_path
from di_effect_tooling.docs.decisions.lifecycle._review_report_inputs import normalized_target_path
from di_effect_tooling.docs.decisions.lifecycle._review_report_inputs import positive_int
from di_effect_tooling.docs.decisions.lifecycle._review_report_inputs import record_id_from_text
from di_effect_tooling.docs.decisions.records.codec import DECISION_RECORDS
from di_effect_tooling.repo.runtime.changed_scope.scope_materialization import (
    resolve_changed_scope_paths,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Types and Constants
# ============================================================================

_STALENESS_TITLE = 'Decision Record Staleness Report'
_DRIFT_TITLE = 'Decision Record Drift Radar'
_SPOT_CHECK_TITLE = 'Decision Record Spot Check'
_EVIDENCE_BUNDLE_TITLE = 'Decision Record Evidence Bundle'
_DRIFT_EDGE_TYPES = frozenset({'implementation', 'spec', 'evidence', 'command'})
_PATH_EDGE_TYPES = frozenset({'implementation', 'spec', 'evidence', 'registry'})
_COMMAND_EDGE_TYPE = 'command'
_COMMAND_PLANE_PATH_PREFIXES = (
    'packages/di-effect-cli/',
    'packages/di-effect-tooling/src/di_effect_tooling/cli/',
)
_COMMAND_ROUTE_PATH_PREFIXES = {
    ('docs', 'decision'): (
        'packages/di-effect-tooling/src/di_effect_tooling/docs/decisions/',
        'packages/di-effect-tooling/src/di_effect_tooling/docs/quality/decisions/',
    ),
    ('docs', 'check'): (
        'packages/di-effect-tooling/src/di_effect_tooling/docs/checks/',
        'packages/di-effect-tooling/src/di_effect_tooling/docs/quality/',
    ),
    ('repo', 'openspec'): (
        'packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_change/',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/',
    ),
    ('repo', 'check'): (
        'packages/di-effect-tooling/src/di_effect_tooling/lint/',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/',
        'packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/commands/checks/',
    ),
}
_OPEN_SPEC_ARCHIVE_PREFIX = 'openspec/changes/archive/'
_MISSING_TARGET_LIMIT = 25
_DECISION_SECTION_MIN_CHARS = 20
_COMMAND_ROUTE_PARTS = 2

# ============================================================================
# Public API
# ============================================================================


def run_staleness(args: object) -> int:
    """Emit a read-only staleness and dangling-evidence report for ADR/DEC records."""
    root = repo_root()
    today_text = str(getattr(args, 'today', '') or '').strip()
    today_value, date_findings = _report_date(today_text)
    review_window_days = positive_int(
        getattr(args, 'review_window_days', 90),
        option='--review-window-days',
        default=90,
        findings=date_findings,
    )
    records = decision_record_views(root)
    graph_records = decision_artifacts_runtime.decision_graph_records(root=root)
    edges = decision_graph_runtime.decision_graph_edges(root, graph_records)
    stale_records = _stale_record_rows(records, today_value, review_window_days)
    archived_refs = _archived_openspec_reference_rows(edges)
    missing_refs = _missing_target_rows(root, edges)
    write_optional_json_report(
        root,
        getattr(args, 'report_json', None),
        staleness_json_payload(
            today_value,
            review_window_days,
            records,
            stale_records,
            archived_refs,
            missing_refs,
            date_findings,
        ),
    )
    emit_structured_check_report(
        _STALENESS_TITLE,
        _staleness_sections(
            today_value,
            review_window_days,
            records,
            stale_records,
            archived_refs,
            missing_refs,
            date_findings,
        ),
        level='error' if date_findings else 'info',
        report_type='decision_staleness_report',
    )
    return 1 if date_findings else 0


def run_drift(args: object) -> int:
    """Emit a read-only radar for changed code/spec paths governed by ADR/DEC records."""
    root = repo_root()
    base_ref = str(getattr(args, 'base_ref', '') or '').strip() or None
    head_ref = str(getattr(args, 'head_ref', '') or '').strip() or None
    changed_paths = _resolve_drift_changed_paths(root, base_ref=base_ref, head_ref=head_ref)
    graph_records = decision_artifacts_runtime.decision_graph_records(root=root)
    edges = decision_graph_runtime.decision_graph_edges(root, graph_records)
    findings: list[str] = []
    if changed_paths is None:
        findings.append('unable to resolve git changed paths')
        changed_paths = []
    matches = _drift_rows(changed_paths, edges)
    failed = bool(findings) or (bool(matches) and bool(getattr(args, 'fail_on_findings', False)))
    write_optional_json_report(
        root,
        getattr(args, 'report_json', None),
        drift_json_payload(base_ref, head_ref, changed_paths, matches, findings, failed=failed),
    )
    emit_structured_check_report(
        _DRIFT_TITLE,
        _drift_sections(base_ref, head_ref, changed_paths, matches, findings),
        level='error' if failed else 'info',
        report_type='decision_drift_report',
    )
    return 1 if failed else 0


def run_spot_check(args: object) -> int:
    """Emit a graph-derived ADR/DEC semantic spot-check report."""
    root = repo_root()
    records = {record.record_id: record for record in decision_record_views(root)}
    graph_records = decision_artifacts_runtime.decision_graph_records(root=root)
    edges = decision_graph_runtime.decision_graph_edges(root, graph_records)
    requested = _spot_check_records(getattr(args, 'records', None), records, edges)
    boundary_findings = decision_boundary_runtime.decision_boundary_findings(root)
    rows, findings = _spot_check_rows(requested, records, edges, boundary_findings)
    write_optional_json_report(
        root,
        getattr(args, 'report_json', None),
        spot_check_json_payload(requested, rows, findings),
    )
    emit_structured_check_report(
        _SPOT_CHECK_TITLE,
        _spot_check_sections(requested, rows, findings),
        level='error' if findings else 'info',
        report_type='decision_spot_check_report',
    )
    return 1 if findings else 0


def run_evidence_bundle(args: object) -> int:
    """Write a local ADR/DEC closeout evidence bundle under ``var/evidence``."""
    root = repo_root()
    output, output_findings = evidence_bundle_output_path(root, getattr(args, 'output', None))
    if output_findings:
        emit_structured_check_report(
            _EVIDENCE_BUNDLE_TITLE,
            [section_payload('Input Findings', bullets=output_findings)],
            level='error',
            report_type='decision_evidence_bundle_report',
        )
        return 1
    base_ref = str(getattr(args, 'base_ref', '') or '').strip() or 'origin/dev'
    head_ref = str(getattr(args, 'head_ref', '') or '').strip() or 'HEAD'
    records = decision_record_views(root)
    graph_records = decision_artifacts_runtime.decision_graph_records(root=root)
    edges = decision_graph_runtime.decision_graph_edges(root, graph_records)
    artifact_updates, artifact_findings = decision_artifacts_runtime.plan_decision_artifact_updates(
        root=root
    )
    payload = evidence_bundle_json_payload(
        root,
        output,
        base_ref=base_ref,
        head_ref=head_ref,
        records=records,
        edges=edges,
        artifact_updates=artifact_updates,
        artifact_findings=artifact_findings,
    )
    write_optional_json_report(root, getattr(args, 'report_json', None), payload)
    output.parent.mkdir(parents=True, exist_ok=True)
    write_text(
        output,
        render_evidence_bundle(
            root,
            base_ref=base_ref,
            head_ref=head_ref,
            records=records,
            edges=edges,
            artifact_updates=artifact_updates,
            artifact_findings=artifact_findings,
        ),
        encoding='utf-8',
        newline='\n',
    )
    emit_structured_check_report(
        _EVIDENCE_BUNDLE_TITLE,
        [
            section_payload(
                'Summary',
                rows=[
                    ('Status', 'written'),
                    ('Output', format_path(root, output)),
                    ('Primary Records', len(records)),
                    ('Graph Edges', len(edges)),
                    ('Generated Artifact Drift', len(artifact_updates)),
                    ('Artifact Findings', len(artifact_findings)),
                ],
            )
        ],
        level='info',
        report_type='decision_evidence_bundle_report',
    )
    return 0


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _DriftRow:
    path: str
    record_id: str
    edge_type: str
    target: str
    recommendation: str


def _report_date(value: str) -> tuple[date, list[str]]:
    if not value:
        return datetime.now(UTC).date(), []
    try:
        return date_from_text(value), []
    except ValueError:
        return datetime.now(UTC).date(), ['--today must use YYYY-MM-DD']


def _stale_record_rows(
    records: Sequence[_DecisionRecordView],
    today_value: date,
    review_window_days: int,
) -> list[tuple[str, object]]:
    rows: list[tuple[str, object]] = []
    for record in records:
        reviewed = _parse_date(record.record_reviewed)
        if reviewed is None:
            rows.append((record.record_id, 'missing Record Review Date'))
            continue
        age = (today_value - reviewed).days
        if age > review_window_days:
            rows.append(
                (
                    record.record_id,
                    f'{age} days since review ({record.record_reviewed})',
                )
            )
    return rows


def _archived_openspec_reference_rows(
    edges: Sequence[decision_graph_runtime.DecisionGraphEdge],
) -> list[str]:
    rows = [
        f'{edge.source} -> {edge.target}'
        for edge in edges
        if edge.target.startswith(_OPEN_SPEC_ARCHIVE_PREFIX)
    ]
    return sorted(set(rows))


def _missing_target_rows(
    root: Path,
    edges: Sequence[decision_graph_runtime.DecisionGraphEdge],
) -> list[str]:
    rows: list[str] = []
    for edge in edges:
        if edge.edge_type not in _PATH_EDGE_TYPES:
            continue
        path = _repo_path_for_target(root, edge.target)
        if path is None or path.exists():
            continue
        rows.append(f'{edge.source} {edge.edge_type} -> {edge.target}')
    return sorted(set(rows))


def _staleness_sections(
    today_value: date,
    review_window_days: int,
    records: Sequence[_DecisionRecordView],
    stale_records: Sequence[tuple[str, object]],
    archived_refs: Sequence[str],
    missing_refs: Sequence[str],
    findings: Sequence[str],
) -> list[dict]:
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', 'blocked' if findings else 'ready'),
                ('Report Date', today_value.isoformat()),
                ('Review Window Days', review_window_days),
                ('Primary Records', len(records)),
                ('Stale Records', len(stale_records)),
                ('Archived OpenSpec Refs', len(archived_refs)),
                ('Missing Path Refs', len(missing_refs)),
            ],
        ),
        section_payload(
            'Stale Records',
            rows=list(stale_records) or [('Records', 'none over review window')],
        ),
        section_payload(
            'Archived OpenSpec References',
            bullets=list(archived_refs) or ['no archived OpenSpec change references'],
        ),
        section_payload(
            'Missing Or Migrated Targets',
            bullets=list(missing_refs[:_MISSING_TARGET_LIMIT])
            or ['no missing decision-linked paths'],
        ),
    ]
    if findings:
        sections.insert(1, section_payload('Input Findings', bullets=list(findings)))
    return sections


def _drift_rows(
    changed_paths: Sequence[str],
    edges: Sequence[decision_graph_runtime.DecisionGraphEdge],
) -> list[_DriftRow]:
    rows: list[_DriftRow] = []
    changed = sorted({str(path or '').strip() for path in changed_paths if str(path or '').strip()})
    for path in changed:
        for edge in edges:
            if edge.edge_type not in _DRIFT_EDGE_TYPES:
                continue
            if not _changed_path_matches_edge(path, edge):
                continue
            rows.append(
                _DriftRow(
                    path=path,
                    record_id=edge.source,
                    edge_type=edge.edge_type,
                    target=edge.target,
                    recommendation=_drift_recommendation(path, edge),
                )
            )
    return sorted(set(rows), key=lambda item: (item.path, item.record_id, item.target))


def _resolve_drift_changed_paths(
    root: Path,
    *,
    base_ref: str | None,
    head_ref: str | None,
) -> tuple[str, ...] | None:
    try:
        return resolve_changed_scope_paths(
            root,
            base=base_ref,
            head=head_ref,
            include_untracked=False,
        )
    except RuntimeError:
        return None


def _drift_sections(
    base_ref: str | None,
    head_ref: str | None,
    changed_paths: Sequence[str],
    matches: Sequence[_DriftRow],
    findings: Sequence[str],
) -> list[dict]:
    rows = [
        (
            item.path,
            f'{item.record_id} {item.edge_type} -> {item.target}; {item.recommendation}',
        )
        for item in matches[:_MISSING_TARGET_LIMIT]
    ]
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Base Ref', base_ref or 'working tree'),
                ('Head Ref', head_ref or 'working tree'),
                ('Changed Paths', len(changed_paths)),
                ('Governed Changed Paths', len({item.path for item in matches})),
                ('Impacted Records', len({item.record_id for item in matches})),
            ],
        ),
        section_payload(
            'Review Candidates',
            rows=rows or [('Candidates', 'no changed governed implementation/spec targets')],
        ),
    ]
    if findings:
        sections.insert(1, section_payload('Findings', bullets=list(findings)))
    return sections


def _changed_path_matches_edge(
    changed_path: str,
    edge: decision_graph_runtime.DecisionGraphEdge,
) -> bool:
    if edge.edge_type == _COMMAND_EDGE_TYPE:
        return _changed_path_matches_command(changed_path, edge.target)
    target = normalized_target_path(edge.target)
    if not target:
        return False
    return changed_path == target or changed_path.startswith(target.rstrip('/') + '/')


def _drift_recommendation(path: str, edge: decision_graph_runtime.DecisionGraphEdge) -> str:
    if path.startswith('openspec/'):
        return 'review linked OpenSpec capability and update record review or semantic version'
    if path.startswith(('packages/', 'tools/', 'scripts/')):
        return 'review implementation impact and update record review or semantic version'
    if edge.edge_type == _COMMAND_EDGE_TYPE:
        return 'review command-surface impact and update DEC/ADR evidence if semantics changed'
    return 'review decision evidence for drift'


def _changed_path_matches_command(changed_path: str, command: str) -> bool:
    tokens = _command_tokens(command)
    if not tokens:
        return False
    if changed_path.startswith(_COMMAND_PLANE_PATH_PREFIXES):
        return True
    return changed_path.startswith(_command_route_prefixes(tokens))


def _command_tokens(command: str) -> tuple[str, ...]:
    tokens = tuple(str(command or '').strip().split())
    if len(tokens) < _COMMAND_ROUTE_PARTS or tokens[0] != 'di-effect':
        return ()
    return tokens[1:]


def _command_route_prefixes(tokens: Sequence[str]) -> tuple[str, ...]:
    if len(tokens) < _COMMAND_ROUTE_PARTS:
        return ()
    return _COMMAND_ROUTE_PATH_PREFIXES.get((tokens[0], tokens[1]), ())


def _spot_check_records(
    raw: object,
    records: dict[str, _DecisionRecordView],
    edges: Sequence[decision_graph_runtime.DecisionGraphEdge],
) -> list[str]:
    text = str(raw or '').strip()
    if not text:
        return _default_spot_check_records(records, edges)
    return [
        DECISION_RECORDS.normalize_record_id(item)
        for item in (part.strip() for part in text.split(','))
        if item
    ]


def _default_spot_check_records(
    records: dict[str, _DecisionRecordView],
    edges: Sequence[decision_graph_runtime.DecisionGraphEdge],
) -> list[str]:
    edge_counts: dict[str, int] = {}
    for edge in edges:
        edge_counts[edge.source] = edge_counts.get(edge.source, 0) + 1
        target_id = record_id_from_text(edge.target)
        if target_id:
            edge_counts[target_id] = edge_counts.get(target_id, 0) + 1
    selected: list[str] = []
    for family, limit in (('ADR', 4), ('DEC', 3)):
        candidates = [
            record
            for record in records.values()
            if record.record_id.startswith(family + '-') and record.status == 'Accepted'
        ]
        ranked = sorted(
            candidates,
            key=lambda record: (
                edge_counts.get(record.record_id, 0),
                record.decision_changed,
                record.record_id,
            ),
            reverse=True,
        )
        selected.extend(record.record_id for record in ranked[:limit])
    return selected


def _spot_check_rows(
    requested: Sequence[str],
    records: dict[str, _DecisionRecordView],
    edges: Sequence[decision_graph_runtime.DecisionGraphEdge],
    boundary_findings: Sequence[str],
) -> tuple[list[tuple[str, str]], list[str]]:
    rows: list[tuple[str, str]] = []
    findings: list[str] = []
    findings_by_record = _boundary_findings_by_record(boundary_findings)
    edges_by_record = _edges_by_source(edges)
    for record_id in requested:
        record = records.get(record_id)
        if record is None:
            findings.append(f'{record_id}: spot-check record is missing')
            continue
        checks = {
            'position': 'review' if findings_by_record.get(record_id) else 'ok',
            'meaning': 'ok' if _has_decision_section(record.text) else 'review',
            'role': 'ok' if edges_by_record.get(record_id) else 'review',
            'mechanism': 'ok' if _mechanism_present(record) else 'review',
            'evidence': 'ok' if _evidence_edges(edges_by_record.get(record_id, [])) else 'review',
        }
        if 'review' in checks.values():
            findings.append(f'{record_id}: spot-check has review column(s)')
        rows.append(
            (
                record_id,
                'position={position}; meaning={meaning}; role={role}; mechanism={mechanism}; evidence={evidence}'.format(
                    **checks
                ),
            )
        )
    return rows, findings


def _spot_check_sections(
    requested: Sequence[str],
    rows: Sequence[tuple[str, str]],
    findings: Sequence[str],
) -> list[dict]:
    sections = [
        section_payload(
            'Summary',
            rows=[
                ('Status', 'ready' if not findings else 'blocked'),
                ('Requested Records', ', '.join(requested)),
                ('Checked Records', len(rows)),
                ('Findings', len(findings)),
            ],
        ),
        section_payload('Five-Column Review', rows=list(rows)),
    ]
    if findings:
        sections.append(section_payload('Findings', bullets=list(findings)))
    return sections


def _boundary_findings_by_record(findings: Sequence[str]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {}
    for finding in findings:
        record_id = record_id_from_text(finding)
        if record_id:
            grouped.setdefault(record_id, []).append(finding)
    return grouped


def _edges_by_source(
    edges: Sequence[decision_graph_runtime.DecisionGraphEdge],
) -> dict[str, list[decision_graph_runtime.DecisionGraphEdge]]:
    grouped: dict[str, list[decision_graph_runtime.DecisionGraphEdge]] = {}
    for edge in edges:
        grouped.setdefault(edge.source, []).append(edge)
    return grouped


def _has_decision_section(text: str) -> bool:
    return (
        '## Decision' in text
        and len(text.split('## Decision', 1)[-1].strip()) > _DECISION_SECTION_MIN_CHARS
    )


def _mechanism_present(record: _DecisionRecordView) -> bool:
    return bool(
        record.decision_version
        and record.decision_changed
        and record.record_reviewed
        and '## Decision Change Ledger' in record.text
    )


def _evidence_edges(
    edges: Sequence[decision_graph_runtime.DecisionGraphEdge],
) -> list[decision_graph_runtime.DecisionGraphEdge]:
    return [edge for edge in edges if edge.edge_type in {'evidence', 'spec', 'registry'}]


def _parse_date(value: str) -> date | None:
    try:
        return date_from_text(value)
    except ValueError:
        return None


def _repo_path_for_target(root: Path, target: str) -> Path | None:
    normalized = normalized_target_path(target)
    if not normalized or normalized.startswith(_COMMAND_EDGE_TYPE):
        return None
    return root / normalized
