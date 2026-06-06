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


def render_trace_summary_markdown(trace_summary: Mapping[str, object]) -> list[str]:
    """Render trace-kind summary distribution tables."""
    lines = [
        '## Trace Summary',
        '',
        '| Metric | Count |',
        '| --- | ---: |',
        f'| Traced rows | {_summary_int(trace_summary, "row_count")} |',
        '',
        '| Trace kind | Count |',
        '| --- | ---: |',
    ]
    for key, value in _sorted_count_items(_mapping(trace_summary.get('trace_kinds'))):
        lines.append(f'| {_escape_table(key)} | {value} |')
    lines.append('')
    return lines


def render_residual_summary_markdown(residual_summary: Mapping[str, object]) -> list[str]:
    """Render residual summary distribution tables."""
    lines = [
        '## Residual Summary',
        '',
        '| Metric | Count |',
        '| --- | ---: |',
        f'| Residual rows | {_summary_int(residual_summary, "row_count")} |',
        '',
        '| Disposition | Count |',
        '| --- | ---: |',
    ]
    for key, value in _sorted_count_items(_mapping(residual_summary.get('dispositions'))):
        lines.append(f'| {_escape_table(key)} | {value} |')
    lines.extend(['', '| Resolution channel | Count |', '| --- | ---: |'])
    for key, value in _sorted_count_items(_mapping(residual_summary.get('resolution_channels'))):
        lines.append(f'| {_escape_table(key)} | {value} |')
    lines.append('')
    return lines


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


def _sorted_count_items(raw: Mapping[str, object]) -> tuple[tuple[str, int], ...]:
    return tuple((str(key), value) for key, value in sorted(raw.items()) if isinstance(value, int))


def _mapping(raw: object) -> Mapping[str, object]:
    if isinstance(raw, Mapping):
        return {str(key): value for key, value in raw.items()}
    return {}


def _summary_int(summary: Mapping[str, object], key: str) -> int:
    value = summary.get(key, 0)
    if isinstance(value, int):
        return value
    return int(str(value or 0))


def _escape_table(value: str) -> str:
    return value.replace('|', '\\|')
