"""OpenSpec control-plane audit summary Markdown renderers.

Responsibility: render row-derived audit summaries as Markdown tables.
Usage: import from the audit report builder.
Boundary: Markdown rendering only; summary data construction stays in summary.py.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

# ============================================================================
# Public API
# ============================================================================


def render_owner_summary_markdown(owner_summary: Mapping[str, object]) -> list[str]:
    """Render owner-capability summary distribution tables."""
    owners = _mapping(owner_summary.get('owners'))
    lines = [
        '## Owner Summary',
        '',
        '| Metric | Count |',
        '| --- | ---: |',
        f'| Owner capabilities | {_summary_int(owner_summary, "owner_capability_count")} |',
        '',
        '| Owner capability | Rows | Covered | Gap | Review |',
        '| --- | ---: | ---: | ---: | ---: |',
    ]
    for owner, raw_counts in sorted(owners.items()):
        counts = _mapping(raw_counts)
        lines.append(
            '| {} | {} | {} | {} | {} |'.format(
                _escape_table(owner),
                _summary_int(counts, 'row_count'),
                _summary_int(counts, 'covered_count'),
                _summary_int(counts, 'gap_count'),
                _summary_int(counts, 'review_count'),
            )
        )
    lines.append('')
    return lines


def render_artifact_summary_markdown(artifact_summary: Mapping[str, object]) -> list[str]:
    """Render related-artifact summary distribution tables."""
    lines = [
        '## Artifact Summary',
        '',
        '| Metric | Count |',
        '| --- | ---: |',
        f'| Rows with artifacts | {_summary_int(artifact_summary, "row_count")} |',
        f'| Artifact references | {_summary_int(artifact_summary, "artifact_count")} |',
        '',
        '| Artifact path | Count |',
        '| --- | ---: |',
    ]
    for key, value in _sorted_count_items(_mapping(artifact_summary.get('artifact_paths'))):
        lines.append(f'| {_escape_table(key)} | {value} |')
    lines.append('')
    return lines


def render_bridge_summary_markdown(bridge_summary: Mapping[str, object]) -> list[str]:
    """Render lifecycle/facet bridge summary distribution tables."""
    lines = [
        '## Lifecycle/Facet Bridge Summary',
        '',
        '| Metric | Count |',
        '| --- | ---: |',
        f'| Bridge rows | {_summary_int(bridge_summary, "row_count")} |',
        '',
        '| Lifecycle stage | Count |',
        '| --- | ---: |',
    ]
    for key, value in _sorted_count_items(_mapping(bridge_summary.get('lifecycle_stages'))):
        lines.append(f'| {_escape_table(key)} | {value} |')
    lines.extend(['', '| Facet dimension | Count |', '| --- | ---: |'])
    for key, value in _sorted_count_items(_mapping(bridge_summary.get('facet_dimensions'))):
        lines.append(f'| {_escape_table(key)} | {value} |')
    lines.append('')
    return lines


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
