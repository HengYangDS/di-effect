"""OpenSpec SDD control-plane audit integrity checks.

Responsibility: build read-only diagnostics for audit inventory shape and traceability.
Usage: import from the audit report builder and focused integrity tests.
Boundary: row-shape diagnostics only; report assembly and Markdown rendering stay separate.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence

import di_effect_tooling.repo.openspec_spec.control_plane_audit.residual as residual
from di_effect_tooling.repo.openspec_spec.control_plane_audit.status import COVERAGE_STATUSES
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import FACET_DIMENSIONS
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import LIFECYCLE_STAGES
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import TRACE_KIND_COMMAND
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import TRACE_KIND_PATH
from di_effect_tooling.repo.openspec_spec.control_plane_audit.summary import TRACE_KINDS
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
# Public API
# ============================================================================


def build_control_plane_audit_integrity(
    rows: Sequence[Mapping[str, object]],
    *,
    boundary_class_ids: Sequence[str],
    artifact_summary: Mapping[str, object] | None = None,
    bridge_summary: Mapping[str, object] | None = None,
    owner_summary: Mapping[str, object] | None = None,
    residual_summary: Mapping[str, object] | None = None,
    trace_summary: Mapping[str, object] | None = None,
    top_level_summary: Mapping[str, object] | None = None,
    boundary_class_summaries: Mapping[str, Mapping[str, object]] | None = None,
) -> dict[str, object]:
    """Build read-only integrity diagnostics for audit inventory rows."""
    known_boundary_classes = frozenset(str(item).strip() for item in boundary_class_ids)
    row_ids = _row_ids(rows)
    duplicate_row_ids = _duplicate_tokens(row_ids)
    rows_without_id = [
        _row_ref(row, index) for index, row in enumerate(rows, start=1) if not _row_id(row)
    ]
    unknown_boundary_classes = sorted(
        {
            str(row.get('boundary_class', '')).strip()
            for row in rows
            if str(row.get('boundary_class', '')).strip()
            and str(row.get('boundary_class', '')).strip() not in known_boundary_classes
        }
    )
    rows_without_boundary_class = [
        _row_ref(row, index)
        for index, row in enumerate(rows, start=1)
        if not str(row.get('boundary_class', '')).strip()
    ]
    rows_without_boundary_rationale = [
        _row_ref(row, index)
        for index, row in enumerate(rows, start=1)
        if not str(row.get('boundary_rationale', '')).strip()
    ]
    rows_without_lifecycle_stage = [
        _row_ref(row, index)
        for index, row in enumerate(rows, start=1)
        if not str(row.get('lifecycle_stage', '')).strip()
    ]
    rows_without_facet_dimensions = [
        _row_ref(row, index)
        for index, row in enumerate(rows, start=1)
        if not _strings(row.get('facet_dimensions'))
    ]
    rows_with_unknown_lifecycle_stage = [
        _row_ref(row, index)
        for index, row in enumerate(rows, start=1)
        if (lifecycle_stage := str(row.get('lifecycle_stage', '')).strip())
        and lifecycle_stage not in LIFECYCLE_STAGES
    ]
    rows_with_unknown_facet_dimensions = [
        _row_ref(row, index)
        for index, row in enumerate(rows, start=1)
        if any(
            dimension not in FACET_DIMENSIONS for dimension in _strings(row.get('facet_dimensions'))
        )
    ]
    rows_without_trace = [
        _row_ref(row, index)
        for index, row in enumerate(rows, start=1)
        if not str(row.get('path', '')).strip() and not str(row.get('command', '')).strip()
    ]
    rows_without_known_trace_kind = [
        _row_ref(row, index)
        for index, row in enumerate(rows, start=1)
        if _trace_kind(row) not in TRACE_KINDS
    ]
    rows_with_trace_kind_mismatch = [
        _row_ref(row, index) for index, row in enumerate(rows, start=1) if _trace_kind_mismatch(row)
    ]
    rows_without_status = [
        _row_ref(row, index)
        for index, row in enumerate(rows, start=1)
        if str(row.get('coverage_status', '')).strip() not in COVERAGE_STATUSES
    ]
    rows_without_mutation_policy = [
        _row_ref(row, index)
        for index, row in enumerate(rows, start=1)
        if row.get('audit_mutation_allowed') is not False
    ]
    rows_with_unknown_residual_disposition = [
        _row_ref(row, index)
        for index, row in enumerate(rows, start=1)
        if _is_residual_signal(row)
        and str(row.get('residual_disposition', '')).strip() not in residual.RESIDUAL_DISPOSITIONS
    ]
    rows_with_unknown_resolution_channel = [
        _row_ref(row, index)
        for index, row in enumerate(rows, start=1)
        if _is_residual_signal(row)
        and str(row.get('resolution_channel', '')).strip() not in residual.RESOLUTION_CHANNELS
    ]
    rows_with_invalid_residual_resolution_channel = [
        _row_ref(row, index)
        for index, row in enumerate(rows, start=1)
        if _has_invalid_residual_resolution_channel(row)
    ]
    residual_summary_mismatches = _residual_summary_mismatches(
        rows,
        residual_summary=residual_summary,
    )
    trace_summary_mismatches = _trace_summary_mismatches(
        rows,
        trace_summary=trace_summary,
    )
    owner_summary_mismatches = _summary_mismatches_if_present(
        'owner_summary',
        owner_summary,
        build_owner_summary(rows),
    )
    artifact_summary_mismatches = _summary_mismatches_if_present(
        'artifact_summary',
        artifact_summary,
        build_artifact_summary(rows),
    )
    bridge_summary_mismatches = _bridge_summary_mismatches(
        rows,
        bridge_summary=bridge_summary,
    )
    summary_surface_mismatches = _summary_surface_mismatches(
        rows,
        boundary_class_ids=boundary_class_ids,
        residual_summary=residual_summary,
        top_level_summary=top_level_summary,
        boundary_class_summaries=boundary_class_summaries,
    )
    checks = {
        'row_ids_unique': not duplicate_row_ids and not rows_without_id,
        'boundary_classes_known': not unknown_boundary_classes and not rows_without_boundary_class,
        'boundary_rationale_present': not rows_without_boundary_rationale,
        'bridge_metadata_present': not rows_without_lifecycle_stage
        and not rows_without_facet_dimensions,
        'bridge_metadata_known': not rows_with_unknown_lifecycle_stage
        and not rows_with_unknown_facet_dimensions,
        'rows_traceable': not rows_without_trace,
        'trace_summary_matches_rows': not rows_without_known_trace_kind
        and not rows_with_trace_kind_mismatch
        and not trace_summary_mismatches,
        'owner_summary_matches_rows': not owner_summary_mismatches,
        'artifact_summary_matches_rows': not artifact_summary_mismatches,
        'bridge_summary_matches_rows': not bridge_summary_mismatches,
        'coverage_status_known': not rows_without_status,
        'audit_mutation_disallowed': not rows_without_mutation_policy,
        'residual_disposition_known': not rows_with_unknown_residual_disposition
        and not rows_with_unknown_resolution_channel,
        'residual_resolution_channel_allowed': not rows_with_invalid_residual_resolution_channel,
        'residual_summary_matches_rows': not residual_summary_mismatches,
        'summary_surfaces_match_rows': not summary_surface_mismatches,
    }
    issue_count = (
        len(duplicate_row_ids)
        + len(rows_without_id)
        + len(unknown_boundary_classes)
        + len(rows_without_boundary_class)
        + len(rows_without_boundary_rationale)
        + len(rows_without_lifecycle_stage)
        + len(rows_without_facet_dimensions)
        + len(rows_with_unknown_lifecycle_stage)
        + len(rows_with_unknown_facet_dimensions)
        + len(rows_without_trace)
        + len(rows_without_known_trace_kind)
        + len(rows_with_trace_kind_mismatch)
        + len(rows_without_status)
        + len(rows_without_mutation_policy)
        + len(rows_with_unknown_residual_disposition)
        + len(rows_with_unknown_resolution_channel)
        + len(rows_with_invalid_residual_resolution_channel)
        + len(residual_summary_mismatches)
        + len(trace_summary_mismatches)
        + len(owner_summary_mismatches)
        + len(artifact_summary_mismatches)
        + len(bridge_summary_mismatches)
        + len(summary_surface_mismatches)
    )
    return {
        'status': 'passed' if issue_count == 0 else 'review',
        'issue_count': issue_count,
        'checks': checks,
        'duplicate_row_ids': duplicate_row_ids,
        'rows_without_id': rows_without_id,
        'unknown_boundary_classes': unknown_boundary_classes,
        'rows_without_boundary_class': rows_without_boundary_class,
        'rows_without_boundary_rationale': rows_without_boundary_rationale,
        'rows_without_lifecycle_stage': rows_without_lifecycle_stage,
        'rows_without_facet_dimensions': rows_without_facet_dimensions,
        'rows_with_unknown_lifecycle_stage': rows_with_unknown_lifecycle_stage,
        'rows_with_unknown_facet_dimensions': rows_with_unknown_facet_dimensions,
        'rows_without_trace': rows_without_trace,
        'rows_without_known_trace_kind': rows_without_known_trace_kind,
        'rows_with_trace_kind_mismatch': rows_with_trace_kind_mismatch,
        'rows_without_status': rows_without_status,
        'rows_without_mutation_policy': rows_without_mutation_policy,
        'rows_with_unknown_residual_disposition': rows_with_unknown_residual_disposition,
        'rows_with_unknown_resolution_channel': rows_with_unknown_resolution_channel,
        'rows_with_invalid_residual_resolution_channel': (
            rows_with_invalid_residual_resolution_channel
        ),
        'residual_summary_mismatches': residual_summary_mismatches,
        'trace_summary_mismatches': trace_summary_mismatches,
        'owner_summary_mismatches': owner_summary_mismatches,
        'artifact_summary_mismatches': artifact_summary_mismatches,
        'bridge_summary_mismatches': bridge_summary_mismatches,
        'summary_surface_mismatches': summary_surface_mismatches,
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _row_ids(rows: Sequence[Mapping[str, object]]) -> tuple[str, ...]:
    return tuple(row_id for row in rows if (row_id := _row_id(row)))


def _row_id(row: Mapping[str, object]) -> str:
    return str(row.get('id', '')).strip()


def _row_ref(row: Mapping[str, object], index: int) -> str:
    row_id = _row_id(row)
    if row_id:
        return f'{row_id}#{index}'
    return f'<missing-id>#{index}'


def _is_residual_signal(row: Mapping[str, object]) -> bool:
    return (
        str(row.get('review_classification', '')).strip() == residual.RESIDUAL_REVIEW_CLASSIFICATION
    )


def _has_invalid_residual_resolution_channel(row: Mapping[str, object]) -> bool:
    if not _is_residual_signal(row):
        return False
    disposition = str(row.get('residual_disposition', '')).strip()
    resolution_channel = str(row.get('resolution_channel', '')).strip()
    if (
        disposition not in residual.RESIDUAL_DISPOSITION_RESOLUTION_CHANNELS
        or resolution_channel not in residual.RESOLUTION_CHANNELS
    ):
        return False
    return resolution_channel not in residual.RESIDUAL_DISPOSITION_RESOLUTION_CHANNELS[disposition]


def _trace_kind(row: Mapping[str, object]) -> str:
    return str(row.get('trace_kind', '')).strip()


def _trace_kind_mismatch(row: Mapping[str, object]) -> bool:
    trace_kind = _trace_kind(row)
    if trace_kind == TRACE_KIND_PATH:
        return not str(row.get('path', '')).strip()
    if trace_kind == TRACE_KIND_COMMAND:
        return not str(row.get('command', '')).strip()
    return False


def _residual_summary_mismatches(
    rows: Sequence[Mapping[str, object]],
    *,
    residual_summary: Mapping[str, object] | None,
) -> list[str]:
    if residual_summary is None:
        return []
    expected = build_residual_summary(rows)
    return [
        key
        for key in ('row_count', 'dispositions', 'resolution_channels')
        if residual_summary.get(key) != expected.get(key)
    ]


def _trace_summary_mismatches(
    rows: Sequence[Mapping[str, object]],
    *,
    trace_summary: Mapping[str, object] | None,
) -> list[str]:
    if trace_summary is None:
        return []
    expected = build_trace_summary(rows)
    return [
        key for key in ('row_count', 'trace_kinds') if trace_summary.get(key) != expected.get(key)
    ]


def _bridge_summary_mismatches(
    rows: Sequence[Mapping[str, object]],
    *,
    bridge_summary: Mapping[str, object] | None,
) -> list[str]:
    if bridge_summary is None:
        return []
    expected = build_bridge_summary(rows)
    return [
        key
        for key in ('row_count', 'lifecycle_stages', 'facet_dimensions')
        if bridge_summary.get(key) != expected.get(key)
    ]


def _summary_surface_mismatches(
    rows: Sequence[Mapping[str, object]],
    *,
    boundary_class_ids: Sequence[str],
    residual_summary: Mapping[str, object] | None,
    top_level_summary: Mapping[str, object] | None,
    boundary_class_summaries: Mapping[str, Mapping[str, object]] | None,
) -> list[str]:
    mismatches: list[str] = []
    class_ids = tuple(str(class_id).strip() for class_id in boundary_class_ids)
    if top_level_summary is not None:
        expected_residual_summary = residual_summary or build_residual_summary(rows)
        mismatches.extend(
            _summary_mismatches(
                'summary',
                top_level_summary,
                build_audit_summary_base(
                    rows,
                    boundary_class_ids=class_ids,
                    residual_summary=expected_residual_summary,
                ),
            )
        )
    if boundary_class_summaries is not None:
        for class_id in class_ids:
            class_rows = tuple(row for row in rows if row.get('boundary_class') == class_id)
            mismatches.extend(
                _summary_mismatches(
                    f'boundary_classes.{class_id}',
                    boundary_class_summaries.get(class_id, {}),
                    build_status_summary(class_rows),
                )
            )
    return mismatches


def _summary_mismatches_if_present(
    prefix: str,
    actual: Mapping[str, object] | None,
    expected: Mapping[str, object],
) -> list[str]:
    if actual is None:
        return []
    return [
        f'{prefix}.{key}'
        for key, expected_value in expected.items()
        if actual.get(key) != expected_value
    ]


def _summary_mismatches(
    prefix: str,
    actual: Mapping[str, object],
    expected: Mapping[str, int],
) -> list[str]:
    return [
        f'{prefix}.{key}'
        for key, expected_value in expected.items()
        if actual.get(key) != expected_value
    ]


def _duplicate_tokens(tokens: Sequence[str]) -> list[str]:
    seen: set[str] = set()
    duplicates: set[str] = set()
    for token in tokens:
        if token in seen:
            duplicates.add(token)
        seen.add(token)
    return sorted(duplicates)


def _strings(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, list | tuple):
        return ()
    return tuple(value for item in raw if (value := str(item).strip()))
