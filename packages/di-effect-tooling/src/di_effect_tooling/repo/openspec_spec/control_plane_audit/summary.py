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

from di_effect_tooling.repo.openspec_spec.control_plane_audit import residual

# ============================================================================
# Public API
# ============================================================================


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


def _value_counts(rows: Sequence[Mapping[str, object]], key: str) -> dict[str, int]:
    counts: dict[str, int] = {}
    for row in rows:
        value = str(row.get(key, '')).strip()
        if value:
            counts[value] = counts.get(value, 0) + 1
    return dict(sorted(counts.items()))


def _sorted_count_items(raw: Mapping[str, object]) -> tuple[tuple[str, int], ...]:
    return tuple((str(key), value) for key, value in sorted(raw.items()) if isinstance(value, int))


def _mapping(raw: object) -> Mapping[str, object]:
    if isinstance(raw, dict):
        return raw
    return {}


def _summary_int(summary: Mapping[str, object], key: str) -> int:
    value = summary.get(key, 0)
    if isinstance(value, int):
        return value
    return int(str(value or 0))


def _escape_table(value: str) -> str:
    return value.replace('|', '\\|')
