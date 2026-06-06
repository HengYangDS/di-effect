"""OpenSpec SDD control-plane audit report builder.

Responsibility: build read-only boundary-class evidence for OpenSpec SDD control-plane review.
Usage: import from the control-plane audit CLI and focused report tests.
Boundary: projection only; validation gates and OpenSpec lifecycle mutations remain separate.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from pathlib import Path
from typing import cast

import di_effect_tooling.repo.openspec_spec.control_plane_audit.residual as residual
from di_effect_tooling.repo.artifact_defaults import OPENSPEC_ARTIFACTS
from di_effect_tooling.repo.openspec_spec.control_plane_audit.integrity import (
    build_control_plane_audit_integrity,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.status import COVERAGE_COVERED
from di_effect_tooling.repo.openspec_spec.control_plane_audit.status import COVERAGE_GAP
from di_effect_tooling.repo.openspec_spec.control_plane_audit.status import COVERAGE_REVIEW
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import TRACE_KIND_COMMAND
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import TRACE_KIND_PATH
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import (
    build_audit_summary_base,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import build_residual_summary
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import build_status_summary
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import build_trace_summary
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import (
    render_residual_summary_markdown,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import (
    render_trace_summary_markdown,
)
from di_effect_tooling.repo.runtime.command_plane_registry.execution.commands import (
    build_command_plane_tool_text,
)

# ============================================================================
# Types and Constants
# ============================================================================

CONTROL_PLANE_AUDIT_SCHEMA_VERSION = 8

_MUTABLE_TRUTH = 'mutable_truth'
_DERIVED_PROJECTION = 'derived_projection'
_VALIDATION_GATE = 'validation_gate'
_RESIDUAL_REVIEW_SIGNAL = 'residual_review_signal'

_BOUNDARY_CLASSES: tuple[dict[str, str], ...] = (
    {
        'id': _MUTABLE_TRUTH,
        'title': 'Mutable Truth',
        'description': 'Surfaces that own OpenSpec requirements, topology metadata, policy, or lifecycle history.',
    },
    {
        'id': _DERIVED_PROJECTION,
        'title': 'Derived Projection',
        'description': 'Generated or report-only surfaces derived from mutable OpenSpec truth.',
    },
    {
        'id': _VALIDATION_GATE,
        'title': 'Validation Gate',
        'description': 'Read-only commands that enforce OpenSpec contracts without owning truth.',
    },
    {
        'id': _RESIDUAL_REVIEW_SIGNAL,
        'title': 'Residual Review Signal',
        'description': 'Evidence classes that require human acceptance before any mutation occurs.',
    },
)

_MUTATION_AUTHORITY = 'explicit OpenSpec change lifecycle'

# ============================================================================
# Public API
# ============================================================================


def build_control_plane_audit_payload(root: Path, *, generated_at: str) -> dict[str, object]:
    """Build the read-only SDD control-plane audit payload."""
    rows = _audit_rows(root)
    residual_summary = build_residual_summary(rows)
    trace_summary = build_trace_summary(rows)
    boundary_class_ids = tuple(boundary_class['id'] for boundary_class in _BOUNDARY_CLASSES)
    boundary_classes: list[dict[str, object]] = []
    boundary_class_summaries: dict[str, dict[str, int]] = {}
    for boundary_class in _BOUNDARY_CLASSES:
        class_id = boundary_class['id']
        class_rows = tuple(row for row in rows if row.get('boundary_class') == class_id)
        class_summary = build_status_summary(class_rows)
        boundary_class_summaries[class_id] = class_summary
        boundary_classes.append(
            {
                **boundary_class,
                'summary': class_summary,
                'rows': list(class_rows),
            }
        )
    summary_base = build_audit_summary_base(
        rows,
        boundary_class_ids=boundary_class_ids,
        residual_summary=residual_summary,
    )
    integrity = build_control_plane_audit_integrity(
        rows,
        boundary_class_ids=boundary_class_ids,
        residual_summary=residual_summary,
        trace_summary=trace_summary,
        top_level_summary=summary_base,
        boundary_class_summaries=boundary_class_summaries,
    )
    summary = {
        **summary_base,
        'integrity_status': integrity['status'],
        'integrity_issue_count': integrity['issue_count'],
    }
    return {
        'schema_version': CONTROL_PLANE_AUDIT_SCHEMA_VERSION,
        'generated_at': generated_at,
        'summary': summary,
        'integrity': integrity,
        'trace_summary': trace_summary,
        'residual_summary': residual_summary,
        'boundary_classes': boundary_classes,
        'rows': list(rows),
    }


def render_control_plane_audit_markdown(payload: Mapping[str, object]) -> str:
    """Render a Markdown review summary for one audit payload."""
    lines = ['# OpenSpec SDD Control Plane Audit', '']
    summary = _mapping(payload.get('summary'))
    integrity = _mapping(payload.get('integrity'))
    trace_summary = _mapping(payload.get('trace_summary'))
    residual_summary = _mapping(payload.get('residual_summary'))
    lines.extend(
        [
            '## Summary',
            '',
            '| Metric | Count |',
            '| --- | ---: |',
            f'| Boundary classes | {_summary_int(summary, "boundary_class_count")} |',
            f'| Rows | {_summary_int(summary, "row_count")} |',
            f'| Covered rows | {_summary_int(summary, "covered_count")} |',
            f'| Gap rows | {_summary_int(summary, "gap_count")} |',
            f'| Review rows | {_summary_int(summary, "review_count")} |',
            '',
        ]
    )
    lines.extend(_render_integrity_markdown(integrity))
    lines.extend(render_trace_summary_markdown(trace_summary))
    lines.extend(render_residual_summary_markdown(residual_summary))
    for boundary_class in _boundary_classes(payload):
        title = str(boundary_class.get('title', boundary_class.get('id', 'Boundary Class')))
        description = str(boundary_class.get('description', '')).strip()
        rows = _rows(boundary_class.get('rows'))
        lines.extend([f'## {title}', ''])
        if description:
            lines.extend([description, ''])
        lines.extend(
            [
                '| Item | Status | Role | Trace | Audit Mutation | Disposition |',
                '| --- | --- | --- | --- | --- | --- |',
            ]
        )
        for row in rows:
            lines.append(
                '| {} | {} | {} | {} | {} | {} |'.format(
                    _escape_table(str(row.get('title', row.get('id', '')))),
                    _escape_table(str(row.get('coverage_status', ''))),
                    _escape_table(str(row.get('role', ''))),
                    _escape_table(_trace_text(row)),
                    'disallowed',
                    _escape_table(str(row.get('residual_disposition', ''))),
                )
            )
        lines.append('')
    return '\n'.join(lines).rstrip() + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _audit_rows(root: Path) -> tuple[dict[str, object], ...]:
    specs_count = _glob_count(root, 'openspec/specs/*/spec.md')
    profile_count = _glob_count(root, 'openspec/specs/*/capability.toml')
    active_change_count = _active_change_count(root)
    archive_count = _archive_change_count(root)
    return (
        _path_row(
            'live-capability-specs',
            _MUTABLE_TRUTH,
            'Live capability specs',
            'Normative capability requirements and scenarios.',
            'openspec/specs/*/spec.md',
            owner_capability='taxonomy-governance',
            observed_count=specs_count,
        ),
        _path_row(
            'capability-local-profiles',
            _MUTABLE_TRUTH,
            'Capability-local profiles',
            'Support metadata for owner tuples, routing questions, and facet hints.',
            'openspec/specs/*/capability.toml',
            owner_capability='taxonomy-governance',
            observed_count=profile_count,
        ),
        _path_row(
            'dynamic-facet-policy',
            _MUTABLE_TRUTH,
            'Dynamic facet policy',
            'Tracked vocabulary and coverage policy for proposal and profile facet metadata.',
            '.config/tooling/repo/openspec_dynamic_facets.toml',
            owner_capability='taxonomy-governance',
            observed_count=_path_exists_count(
                root, '.config/tooling/repo/openspec_dynamic_facets.toml'
            ),
        ),
        _path_row(
            'active-changes',
            _MUTABLE_TRUTH,
            'Active OpenSpec changes',
            'In-flight proposal, task, design, and delta lifecycle surfaces.',
            'openspec/changes/*/',
            owner_capability='openspec-validation',
            observed_count=active_change_count,
            required_count=0,
            covered_reason='active change surface is present; zero active changes is an idle lifecycle state',
        ),
        _path_row(
            'archive-history',
            _MUTABLE_TRUTH,
            'Archived OpenSpec history',
            'Closed proposal history retained as immutable lifecycle record.',
            'openspec/changes/archive/',
            owner_capability='openspec-validation',
            observed_count=archive_count,
            required_count=0,
            covered_reason='archive surface is present; archive inventory count is review context',
        ),
        _path_row(
            'taxonomy-overview',
            _DERIVED_PROJECTION,
            'Taxonomy overview',
            'Generated navigation and routing projection over live capability profiles.',
            'openspec/specs/README.md',
            owner_capability='openspec-validation',
            observed_count=_path_exists_count(root, 'openspec/specs/README.md'),
            generator_command=build_command_plane_tool_text('repo.openspec.taxonomy.check'),
        ),
        _projection_row(
            'routing-signals-report',
            'Routing signals',
            'Advisory route coverage, facet pressure, and residual governance report.',
            command=build_command_plane_tool_text('repo.openspec.routing-signals'),
            report_json=OPENSPEC_ARTIFACTS.routing_signals.report_json,
            report_markdown=OPENSPEC_ARTIFACTS.routing_signals.report_markdown,
            owner_capability='openspec-validation',
        ),
        _projection_row(
            'profile-repair-plan',
            'Profile repair plan',
            'Bounded review queue derived from routing-signal profile pressure.',
            command=build_command_plane_tool_text('repo.openspec.profile-repair.plan'),
            report_json=OPENSPEC_ARTIFACTS.profile_repair_plan.report_json,
            report_markdown=OPENSPEC_ARTIFACTS.profile_repair_plan.report_markdown,
            owner_capability='openspec-validation',
        ),
        _projection_row(
            'sdd-control-plane-audit-report',
            'SDD control-plane audit report',
            'This read-only boundary-class evidence projection.',
            command=build_command_plane_tool_text('repo.openspec.control-plane-audit'),
            report_json=OPENSPEC_ARTIFACTS.control_plane_audit.report_json,
            report_markdown=OPENSPEC_ARTIFACTS.control_plane_audit.report_markdown,
            owner_capability='openspec-validation',
        ),
        _command_row(
            'change-completeness-gate',
            _VALIDATION_GATE,
            'Change completeness gate',
            'Enforces active proposal completeness and proposal-capability consistency.',
            build_command_plane_tool_text('repo.openspec.check.change-completeness'),
            owner_capability='openspec-validation',
        ),
        _command_row(
            'spec-deltas-gate',
            _VALIDATION_GATE,
            'Spec deltas gate',
            'Requires OpenSpec deltas for changed implementation surfaces.',
            build_command_plane_tool_text('repo.openspec.check.spec-deltas'),
            owner_capability='openspec-validation',
        ),
        _command_row(
            'live-spec-diff-gate',
            _VALIDATION_GATE,
            'Live spec diff gate',
            'Protects live scenario retention and requires removal or rename authorization.',
            build_command_plane_tool_text('repo.openspec.check.live-spec-diff'),
            owner_capability='openspec-validation',
        ),
        _command_row(
            'capability-profiles-gate',
            _VALIDATION_GATE,
            'Capability profiles gate',
            'Checks profile presence, owner tuple uniqueness, and facet vocabulary references.',
            build_command_plane_tool_text('repo.openspec.check.capability-profiles'),
            owner_capability='openspec-validation',
        ),
        _command_row(
            'taxonomy-check-gate',
            _VALIDATION_GATE,
            'Taxonomy check gate',
            'Checks the generated taxonomy overview against live capability profiles.',
            build_command_plane_tool_text('repo.openspec.taxonomy.check'),
            owner_capability='openspec-validation',
        ),
        _command_row(
            'artifact-paths-gate',
            _VALIDATION_GATE,
            'Artifact paths gate',
            'Rejects noncanonical OpenSpec artifact path mentions in governed text.',
            build_command_plane_tool_text('repo.openspec.check.artifact-paths'),
            owner_capability='openspec-validation',
        ),
        _command_row(
            'archive-layout-gate',
            _VALIDATION_GATE,
            'Archive layout gate',
            'Checks canonical OpenSpec archive layout.',
            build_command_plane_tool_text('repo.openspec.archive-layout', '--check'),
            owner_capability='openspec-validation',
        ),
        _command_row(
            'official-change-validation',
            _VALIDATION_GATE,
            'Official change validation',
            'Delegates active change validation to the official OpenSpec CLI.',
            build_command_plane_tool_text('repo.openspec.official', 'validate', '--changes'),
            owner_capability='openspec-validation',
        ),
        _command_row(
            'official-spec-validation',
            _VALIDATION_GATE,
            'Official spec validation',
            'Delegates live spec validation to the official OpenSpec CLI.',
            build_command_plane_tool_text('repo.openspec.official', 'validate', '--specs'),
            owner_capability='openspec-validation',
        ),
        _residual_row(
            'archived-invalid-facet-diagnostics',
            'Archived invalid facet diagnostics',
            'Archived facet metadata that no longer resolves through the tracked dynamic facet policy.',
            evidence_command=build_command_plane_tool_text('repo.openspec.routing-signals'),
            related_path='openspec/changes/archive/',
            residual_disposition=residual.RESIDUAL_DISPOSITION_ARCHIVE_RETAINED,
            resolution_channel=residual.RESOLUTION_CHANNEL_ROUTING_REVIEW,
            closure_action='retain archive history unless an explicit OpenSpec change accepts repair',
        ),
        _residual_row(
            'no-history-live-capabilities',
            'No-history live capability signals',
            'Live capabilities without scanned proposal history, treated as adoption evidence.',
            evidence_command=build_command_plane_tool_text('repo.openspec.routing-signals'),
            related_path='openspec/specs/',
            residual_disposition=residual.RESIDUAL_DISPOSITION_ADOPTION_EVIDENCE,
            resolution_channel=residual.RESOLUTION_CHANNEL_ROUTING_REVIEW,
            closure_action='review routing evidence before declaring new capability history debt',
        ),
        _residual_row(
            'stale-generated-projections',
            'Stale generated projection signals',
            'Generated taxonomy or artifact projections that must be regenerated by their owner commands.',
            evidence_command=build_command_plane_tool_text('repo.openspec.taxonomy.check'),
            related_path='openspec/specs/README.md',
            residual_disposition=residual.RESIDUAL_DISPOSITION_PROJECTION_REGENERATION,
            resolution_channel=residual.RESOLUTION_CHANNEL_PROJECTION_REGENERATION,
            closure_action='rerun the owning projection command through an explicit change',
        ),
        _residual_row(
            'workspace-lifecycle-residue',
            'Workspace lifecycle residue',
            'Pending active or archived lifecycle mutations after OpenSpec archive operations.',
            evidence_command=build_command_plane_tool_text(
                'repo.openspec.check.change-completeness'
            ),
            related_path='openspec/changes/',
            residual_disposition=residual.RESIDUAL_DISPOSITION_LIFECYCLE_CLOSEOUT,
            resolution_channel=residual.RESOLUTION_CHANNEL_LIFECYCLE_CLOSEOUT,
            closure_action='complete commit or closeout lifecycle before treating residue as clear',
        ),
    )


def _render_integrity_markdown(integrity: Mapping[str, object]) -> list[str]:
    checks = _mapping(integrity.get('checks'))
    lines = [
        '## Integrity',
        '',
        '| Metric | Value |',
        '| --- | --- |',
        f'| Status | {_escape_table(str(integrity.get("status", "")))} |',
        f'| Issue count | {_summary_int(integrity, "issue_count")} |',
        '',
        '| Check | Status |',
        '| --- | --- |',
    ]
    for check_name in (
        'row_ids_unique',
        'boundary_classes_known',
        'rows_traceable',
        'trace_summary_matches_rows',
        'coverage_status_known',
        'audit_mutation_disallowed',
        'residual_disposition_known',
        'residual_summary_matches_rows',
        'summary_surfaces_match_rows',
    ):
        lines.append(
            '| {} | {} |'.format(
                _escape_table(check_name),
                'passed' if checks.get(check_name) is True else 'review',
            )
        )
    lines.append('')
    return lines


def _path_row(
    row_id: str,
    boundary_class: str,
    title: str,
    role: str,
    path: str,
    *,
    owner_capability: str,
    observed_count: int,
    required_count: int = 1,
    covered_reason: str = '',
    generator_command: str = '',
) -> dict[str, object]:
    row = _base_row(row_id, boundary_class, title, role, owner_capability=owner_capability)
    coverage_status = (
        COVERAGE_GAP if required_count > 0 and observed_count < required_count else COVERAGE_COVERED
    )
    status_reason = (
        f'observed {observed_count}; required at least {required_count}'
        if coverage_status == COVERAGE_GAP
        else covered_reason or f'observed {observed_count}'
    )
    row.update(
        {
            'path': path,
            'trace_kind': TRACE_KIND_PATH,
            'observed_count': observed_count,
            'required_count': required_count,
            'coverage_status': coverage_status,
            'status_reason': status_reason,
        }
    )
    if generator_command:
        row['generator_command'] = generator_command
    return row


def _projection_row(
    row_id: str,
    title: str,
    role: str,
    *,
    command: str,
    report_json: str,
    report_markdown: str | None,
    owner_capability: str,
) -> dict[str, object]:
    row = _base_row(
        row_id,
        _DERIVED_PROJECTION,
        title,
        role,
        owner_capability=owner_capability,
    )
    related_paths = [report_json]
    if report_markdown:
        related_paths.append(report_markdown)
    row.update(
        {
            'command': command,
            'trace_kind': TRACE_KIND_COMMAND,
            'related_paths': related_paths,
            'coverage_status': COVERAGE_COVERED,
            'review_classification': 'projection',
            'status_reason': 'projection command identity is registered',
        }
    )
    return row


def _command_row(
    row_id: str,
    boundary_class: str,
    title: str,
    role: str,
    command: str,
    *,
    owner_capability: str,
) -> dict[str, object]:
    row = _base_row(row_id, boundary_class, title, role, owner_capability=owner_capability)
    row.update(
        {
            'command': command,
            'trace_kind': TRACE_KIND_COMMAND,
            'coverage_status': COVERAGE_COVERED,
            'review_classification': 'gate',
            'status_reason': 'validation gate command identity is registered',
        }
    )
    return row


def _residual_row(
    row_id: str,
    title: str,
    role: str,
    *,
    evidence_command: str,
    related_path: str,
    residual_disposition: str,
    resolution_channel: str,
    closure_action: str,
) -> dict[str, object]:
    row = _base_row(
        row_id,
        _RESIDUAL_REVIEW_SIGNAL,
        title,
        role,
        owner_capability='openspec-validation',
    )
    row.update(
        {
            'command': evidence_command,
            'trace_kind': TRACE_KIND_COMMAND,
            'related_paths': [related_path],
            'coverage_status': COVERAGE_REVIEW,
            'review_classification': residual.RESIDUAL_REVIEW_CLASSIFICATION,
            'residual_disposition': residual_disposition,
            'resolution_channel': resolution_channel,
            'closure_action': closure_action,
            'status_reason': 'residual evidence requires explicit review before mutation',
        }
    )
    return row


def _base_row(
    row_id: str,
    boundary_class: str,
    title: str,
    role: str,
    *,
    owner_capability: str,
) -> dict[str, object]:
    return {
        'id': row_id,
        'boundary_class': boundary_class,
        'title': title,
        'role': role,
        'owner_capability': owner_capability,
        'audit_mutation_allowed': False,
        'mutation_authority': _MUTATION_AUTHORITY,
    }


def _glob_count(root: Path, pattern: str) -> int:
    return len(tuple(root.glob(pattern)))


def _path_exists_count(root: Path, relative_path: str) -> int:
    return int((root / relative_path).exists())


def _active_change_count(root: Path) -> int:
    changes_root = root / 'openspec' / 'changes'
    if not changes_root.is_dir():
        return 0
    return sum(
        1
        for child in changes_root.iterdir()
        if child.is_dir() and child.name != 'archive' and not child.name.startswith('.')
    )


def _archive_change_count(root: Path) -> int:
    archive_root = root / 'openspec' / 'changes' / 'archive'
    if not archive_root.is_dir():
        return 0
    return sum(1 for child in archive_root.iterdir() if child.is_dir())


def _boundary_classes(payload: Mapping[str, object]) -> tuple[Mapping[str, object], ...]:
    raw = payload.get('boundary_classes', ())
    if not isinstance(raw, list | tuple):
        return ()
    return tuple(cast(Mapping[str, object], item) for item in raw if isinstance(item, dict))


def _rows(raw: object) -> tuple[Mapping[str, object], ...]:
    if not isinstance(raw, list | tuple):
        return ()
    return tuple(cast(Mapping[str, object], item) for item in raw if isinstance(item, dict))


def _mapping(raw: object) -> Mapping[str, object]:
    if isinstance(raw, dict):
        return cast(Mapping[str, object], raw)
    return {}


def _summary_int(summary: Mapping[str, object], key: str) -> int:
    value = summary.get(key, 0)
    if isinstance(value, int):
        return value
    return int(str(value or 0))


def _trace_text(row: Mapping[str, object]) -> str:
    command = str(row.get('command', '')).strip()
    if command:
        return f'`{command}`'
    path = str(row.get('path', '')).strip()
    if path:
        return f'`{path}`'
    return ''


def _escape_table(value: str) -> str:
    return value.replace('|', '\\|')
