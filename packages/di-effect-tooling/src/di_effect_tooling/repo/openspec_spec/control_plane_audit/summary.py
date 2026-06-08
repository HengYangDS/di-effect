"""OpenSpec control-plane audit summary helpers.

Responsibility: build and render derived audit summary sections.
Usage: import from the audit report builder.
Boundary: derived summaries only; audit row construction and integrity checks stay separate.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence

import di_effect_tooling.repo.openspec_spec.control_plane_audit.residual as residual
from di_effect_tooling.repo.openspec_spec.control_plane_audit.status import COVERAGE_COVERED
from di_effect_tooling.repo.openspec_spec.control_plane_audit.status import COVERAGE_GAP
from di_effect_tooling.repo.openspec_spec.control_plane_audit.status import COVERAGE_REVIEW

# ============================================================================
# Types and Constants
# ============================================================================

TRACE_KIND_COMMAND = 'command'
TRACE_KIND_PATH = 'path'
TRACE_KINDS = frozenset((TRACE_KIND_COMMAND, TRACE_KIND_PATH))

LIFECYCLE_STAGE_TRUTH_AUTHORING = 'truth_authoring'
LIFECYCLE_STAGE_PROJECTION_GENERATION = 'projection_generation'
LIFECYCLE_STAGE_VALIDATION_GATE = 'validation_gate'
LIFECYCLE_STAGE_REVIEW_CLOSEOUT = 'review_closeout'
LIFECYCLE_STAGES = frozenset(
    (
        LIFECYCLE_STAGE_TRUTH_AUTHORING,
        LIFECYCLE_STAGE_PROJECTION_GENERATION,
        LIFECYCLE_STAGE_VALIDATION_GATE,
        LIFECYCLE_STAGE_REVIEW_CLOSEOUT,
    )
)

FACET_DIMENSION_AUTHORITY = 'facet:authority'
FACET_DIMENSION_CONSUMER = 'facet:consumer'
FACET_DIMENSION_EXECUTION = 'facet:execution'
FACET_DIMENSION_LIFECYCLE = 'facet:lifecycle'
FACET_DIMENSION_SURFACE = 'facet:surface'
FACET_DIMENSIONS = frozenset(
    (
        FACET_DIMENSION_AUTHORITY,
        FACET_DIMENSION_CONSUMER,
        FACET_DIMENSION_EXECUTION,
        FACET_DIMENSION_LIFECYCLE,
        FACET_DIMENSION_SURFACE,
    )
)

# ============================================================================
# Public API
# ============================================================================


def build_status_summary(rows: Sequence[Mapping[str, object]]) -> dict[str, int]:
    """Build row coverage status counts for an audit row set."""
    return {
        'row_count': len(rows),
        'covered_count': _coverage_count(rows, COVERAGE_COVERED),
        'gap_count': _coverage_count(rows, COVERAGE_GAP),
        'review_count': _coverage_count(rows, COVERAGE_REVIEW),
    }


def build_audit_summary_base(
    rows: Sequence[Mapping[str, object]],
    *,
    boundary_class_ids: Sequence[str],
    residual_summary: Mapping[str, object],
) -> dict[str, int]:
    """Build top-level row-derived audit summary counts without integrity status."""
    class_ids = tuple(str(class_id).strip() for class_id in boundary_class_ids)
    summary = {
        **build_status_summary(rows),
        'boundary_class_count': len(class_ids),
        'residual_disposition_count': len(_mapping(residual_summary.get('dispositions'))),
        'resolution_channel_count': len(_mapping(residual_summary.get('resolution_channels'))),
    }
    for class_id in class_ids:
        summary[class_id] = sum(1 for row in rows if row.get('boundary_class') == class_id)
    return summary


def build_residual_summary(rows: Sequence[Mapping[str, object]]) -> dict[str, object]:
    """Build derived residual distribution counts from audit rows."""
    residual_rows = tuple(
        row
        for row in rows
        if row.get('review_classification') == residual.RESIDUAL_REVIEW_CLASSIFICATION
    )
    return {
        'row_count': len(residual_rows),
        'dispositions': _value_counts(residual_rows, 'residual_disposition'),
        'resolution_channels': _value_counts(residual_rows, 'resolution_channel'),
    }


def build_trace_summary(rows: Sequence[Mapping[str, object]]) -> dict[str, object]:
    """Build derived trace-kind distribution counts from audit rows."""
    trace_kinds = _value_counts_for_values(rows, 'trace_kind', TRACE_KINDS)
    return {
        'row_count': sum(trace_kinds.values()),
        'trace_kinds': trace_kinds,
    }


def build_owner_summary(rows: Sequence[Mapping[str, object]]) -> dict[str, object]:
    """Build derived owner-capability distribution counts from audit rows."""
    owners: dict[str, dict[str, int]] = {}
    for row in rows:
        owner = str(row.get('owner_capability', '')).strip()
        if not owner:
            continue
        owner_rows = owners.setdefault(
            owner,
            {'row_count': 0, 'covered_count': 0, 'gap_count': 0, 'review_count': 0},
        )
        owner_rows['row_count'] += 1
        status = str(row.get('coverage_status', '')).strip()
        if status == COVERAGE_COVERED:
            owner_rows['covered_count'] += 1
        elif status == COVERAGE_GAP:
            owner_rows['gap_count'] += 1
        elif status == COVERAGE_REVIEW:
            owner_rows['review_count'] += 1
    return {
        'owner_capability_count': len(owners),
        'owners': dict(sorted(owners.items())),
    }


def build_artifact_summary(rows: Sequence[Mapping[str, object]]) -> dict[str, object]:
    """Build derived related-artifact path counts from audit rows."""
    artifact_paths: dict[str, int] = {}
    row_count = 0
    for row in rows:
        paths = tuple(_strings(row.get('related_paths')))
        if not paths:
            continue
        row_count += 1
        for path in paths:
            artifact_paths[path] = artifact_paths.get(path, 0) + 1
    return {
        'row_count': row_count,
        'artifact_count': sum(artifact_paths.values()),
        'artifact_paths': dict(sorted(artifact_paths.items())),
    }


def build_bridge_summary(rows: Sequence[Mapping[str, object]]) -> dict[str, object]:
    """Build derived lifecycle/facet bridge counts from audit rows."""
    bridge_rows = tuple(
        row
        for row in rows
        if str(row.get('lifecycle_stage', '')).strip() and _strings(row.get('facet_dimensions'))
    )
    return {
        'row_count': len(bridge_rows),
        'lifecycle_stages': _value_counts(bridge_rows, 'lifecycle_stage'),
        'facet_dimensions': _facet_dimension_counts(bridge_rows),
    }


# ============================================================================
# Private Helpers
# ============================================================================


def _coverage_count(rows: Sequence[Mapping[str, object]], status: str) -> int:
    return sum(1 for row in rows if row.get('coverage_status') == status)


def _value_counts(rows: Sequence[Mapping[str, object]], key: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        value = str(row.get(key, '')).strip()
        if value:
            counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


def _value_counts_for_values(
    rows: Sequence[Mapping[str, object]],
    key: str,
    accepted_values: frozenset[str],
) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        value = str(row.get(key, '')).strip()
        if value in accepted_values:
            counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


def _strings(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, list | tuple):
        return ()
    return tuple(value for item in raw if (value := str(item).strip()))


def _facet_dimension_counts(rows: Sequence[Mapping[str, object]]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        for dimension in _strings(row.get('facet_dimensions')):
            counts[dimension] = counts.get(dimension, 0) + 1
    return dict(sorted(counts.items()))


def _mapping(raw: object) -> Mapping[str, object]:
    if isinstance(raw, Mapping):
        return {str(key): value for key, value in raw.items()}
    return {}
