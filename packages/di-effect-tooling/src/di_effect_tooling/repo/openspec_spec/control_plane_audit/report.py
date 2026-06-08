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

from di_effect_tooling.repo.openspec_spec.control_plane_audit._summary_markdown import (
    render_artifact_summary_markdown,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit._summary_markdown import (
    render_bridge_summary_markdown,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit._summary_markdown import (
    render_owner_summary_markdown,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit._summary_markdown import (
    render_residual_summary_markdown,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit._summary_markdown import (
    render_trace_summary_markdown,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.integrity import (
    build_control_plane_audit_integrity,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.inventory import (
    boundary_class_definitions,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.inventory import boundary_class_ids
from di_effect_tooling.repo.openspec_spec.control_plane_audit.inventory import (
    build_control_plane_audit_rows,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import build_artifact_summary
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import (
    build_audit_summary_base,
)
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import build_bridge_summary
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import build_owner_summary
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import build_residual_summary
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import build_status_summary
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import build_trace_summary

# ============================================================================
# Types and Constants
# ============================================================================

CONTROL_PLANE_AUDIT_SCHEMA_VERSION = 11

# ============================================================================
# Public API
# ============================================================================


def build_control_plane_audit_payload(root: Path, *, generated_at: str) -> dict[str, object]:
    """Build the read-only SDD control-plane audit payload."""
    rows = build_control_plane_audit_rows(root)
    residual_summary = build_residual_summary(rows)
    trace_summary = build_trace_summary(rows)
    owner_summary = build_owner_summary(rows)
    artifact_summary = build_artifact_summary(rows)
    bridge_summary = build_bridge_summary(rows)
    class_ids = boundary_class_ids()
    boundary_classes: list[dict[str, object]] = []
    boundary_class_summaries: dict[str, dict[str, int]] = {}
    for boundary_class in boundary_class_definitions():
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
        boundary_class_ids=class_ids,
        residual_summary=residual_summary,
    )
    integrity = build_control_plane_audit_integrity(
        rows,
        boundary_class_ids=class_ids,
        artifact_summary=artifact_summary,
        bridge_summary=bridge_summary,
        owner_summary=owner_summary,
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
        'owner_summary': owner_summary,
        'artifact_summary': artifact_summary,
        'bridge_summary': bridge_summary,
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
    owner_summary = _mapping(payload.get('owner_summary'))
    artifact_summary = _mapping(payload.get('artifact_summary'))
    bridge_summary = _mapping(payload.get('bridge_summary'))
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
    lines.extend(render_owner_summary_markdown(owner_summary))
    lines.extend(render_artifact_summary_markdown(artifact_summary))
    lines.extend(render_bridge_summary_markdown(bridge_summary))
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
                '| Item | Status | Role | Boundary Rationale | Trace | Audit Mutation | Disposition |',
                '| --- | --- | --- | --- | --- | --- | --- |',
            ]
        )
        lines.extend(
            '| {} | {} | {} | {} | {} | {} | {} |'.format(
                _escape_table(str(row.get('title', row.get('id', '')))),
                _escape_table(str(row.get('coverage_status', ''))),
                _escape_table(str(row.get('role', ''))),
                _escape_table(str(row.get('boundary_rationale', ''))),
                _escape_table(_trace_text(row)),
                'disallowed',
                _escape_table(str(row.get('residual_disposition', ''))),
            )
            for row in rows
        )
        lines.append('')
    return '\n'.join(lines).rstrip() + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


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
    lines.extend(
        '| {} | {} |'.format(
            _escape_table(check_name),
            'passed' if checks.get(check_name) is True else 'review',
        )
        for check_name in (
            'row_ids_unique',
            'boundary_classes_known',
            'boundary_rationale_present',
            'rows_traceable',
            'trace_summary_matches_rows',
            'owner_summary_matches_rows',
            'artifact_summary_matches_rows',
            'bridge_metadata_present',
            'bridge_metadata_known',
            'bridge_summary_matches_rows',
            'coverage_status_known',
            'audit_mutation_disallowed',
            'residual_disposition_known',
            'residual_resolution_channel_allowed',
            'residual_summary_matches_rows',
            'summary_surfaces_match_rows',
        )
    )
    lines.append('')
    return lines


def _boundary_classes(payload: Mapping[str, object]) -> tuple[Mapping[str, object], ...]:
    raw = payload.get('boundary_classes', ())
    if not isinstance(raw, list | tuple):
        return ()
    return tuple(cast('Mapping[str, object]', item) for item in raw if isinstance(item, dict))


def _rows(raw: object) -> tuple[Mapping[str, object], ...]:
    if not isinstance(raw, list | tuple):
        return ()
    return tuple(cast('Mapping[str, object]', item) for item in raw if isinstance(item, dict))


def _mapping(raw: object) -> Mapping[str, object]:
    if isinstance(raw, dict):
        return cast('Mapping[str, object]', raw)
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
