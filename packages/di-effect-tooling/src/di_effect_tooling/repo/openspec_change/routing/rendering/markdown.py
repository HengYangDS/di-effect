"""OpenSpec routing markdown rendering owner.

Responsibility: render machine-readable routing snapshots into stable markdown summaries.
Usage: import from routing snapshot tests and report callers.
Boundary: routing-signal markdown assembly plus owner-local coercion and section rendering helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import List
from typing import Mapping
from typing import Sequence

from di_effect_tooling.runtime.shape import optional_text

# ============================================================================
# Public API
# ============================================================================


def render_routing_signal_markdown(snapshot: Dict[str, object]) -> str:
    """Render one markdown summary for a routing-signal snapshot."""
    summary = _as_dict(snapshot.get('summary'))
    signals = _as_dict_list(snapshot.get('signals'))
    family_coverage = _as_dict_list(snapshot.get('family_coverage'))
    history_gaps = _as_dict(snapshot.get('history_gaps'))
    facet_coverage = _as_dict(snapshot.get('facet_coverage'))
    facet_issues = _as_dict_list(snapshot.get('facet_issues'))
    topology_health = _as_dict(snapshot.get('topology_health'))
    unresolved = _as_dict_list(snapshot.get('unresolved_routes'))

    lines = [
        '# OpenSpec Routing Signals',
        '',
        '- Live capabilities: {}'.format(_dict_int(summary, 'live_capabilities')),
        '- Families declared: {}'.format(_dict_int(summary, 'families_declared')),
        '- Families used: {}'.format(_dict_int(summary, 'families_used')),
        '- Active changes scanned: {}'.format(_dict_int(summary, 'active_changes_scanned')),
        '- Archived changes scanned: {}'.format(_dict_int(summary, 'archived_changes_scanned')),
        '- Proposal entries scanned: {}'.format(_dict_int(summary, 'proposal_entries_scanned')),
        '- Resolved entries: {}'.format(_dict_int(summary, 'resolved_entries')),
        '- Invalid facet entries: {}'.format(_dict_int(summary, 'invalid_facet_entries')),
        '- Entries without `change=`: {}'.format(_dict_int(summary, 'entries_without_change')),
        '- Entries with facets: {}'.format(_dict_int(summary, 'entries_with_facets')),
        '- Unresolved routes: {}'.format(_dict_int(summary, 'unresolved_routes')),
        '- Live capabilities without history: {}'.format(
            _dict_int(summary, 'unused_live_capabilities')
        ),
        '',
    ]
    lines.extend(_render_signal_table(signals))
    lines.extend(['', '## Capability Routing Aids', ''])
    lines.extend(_render_routing_aids(signals))
    lines.extend(['', '## Family Coverage', ''])
    lines.extend(_render_family_coverage(family_coverage))
    lines.extend(['', '## Facet Coverage', ''])
    lines.extend(_render_facet_coverage(_as_dict_list(facet_coverage.get('axes'))))
    lines.extend(['', '## Topology Health', ''])
    lines.extend(_render_topology_health(topology_health))
    lines.extend(['', '## Metadata Gaps', ''])
    lines.extend(_render_metadata_gaps(_as_dict_list(history_gaps.get('entries_without_change'))))
    lines.extend(['', '## Facet Issues', ''])
    lines.extend(_render_facet_issues(facet_issues))
    lines.extend(['', '## Unresolved Routes', ''])
    lines.extend(_render_unresolved_routes(unresolved))
    return '\n'.join(lines).rstrip() + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _dict_int(mapping: Mapping[str, object], key: str) -> int:
    value = mapping.get(key, 0)
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return 0
    return 0


def _as_dict(value: object) -> Dict[str, object]:
    if not isinstance(value, dict):
        return {}
    result: Dict[str, object] = {}
    for key, item in value.items():
        if isinstance(key, str):
            result[key] = item
    return result


def _as_dict_list(value: object) -> List[Dict[str, object]]:
    if not isinstance(value, list):
        return []
    result: List[Dict[str, object]] = []
    for item in value:
        if isinstance(item, dict):
            result.append(_as_dict(item))
    return result


def _as_string_list(value: object) -> List[str]:
    if not isinstance(value, list):
        return []
    result: List[str] = []
    for item in value:
        text = str(item or '').strip()
        if text:
            result.append(text)
    return result


def _or_not_applicable(value: object) -> str:
    text = str(value or '').strip()
    return text or 'n/a'


def _render_signal_table(signals: Sequence[Dict[str, object]]) -> List[str]:
    lines = [
        '## Live Coverage',
        '',
        '| Capability | Family | Owner Object | Primary Invariant | Active | Archived | Total | Last Seen |',
        '| --- | --- | --- | --- | --- | --- | --- | --- |',
    ]
    for signal in signals:
        state = optional_text(signal.get('last_seen_state'))
        change_name = optional_text(signal.get('last_seen_change'))
        last_seen = 'none' if state is None or change_name is None else f'{state}:{change_name}'
        lines.append(
            '| `{}` | `{}` | `{}` | {} | {} | {} | {} | {} |'.format(
                str(signal.get('capability') or ''),
                _or_not_applicable(signal.get('family')),
                _or_not_applicable(signal.get('owner_object')),
                _or_not_applicable(signal.get('primary_invariant')),
                _dict_int(signal, 'active_count'),
                _dict_int(signal, 'archived_count'),
                _dict_int(signal, 'total_count'),
                last_seen,
            )
        )
    return lines


def _render_routing_aids(signals: Sequence[Dict[str, object]]) -> List[str]:
    lines: List[str] = []
    for signal in signals:
        capability = str(signal.get('capability') or '')
        decision_axes = _as_string_list(signal.get('decision_axes'))
        axes_text = ', '.join(f'`{axis}`' for axis in decision_axes) or 'none'
        question = _or_not_applicable(signal.get('routing_question'))
        invariant = _or_not_applicable(signal.get('primary_invariant'))
        lines.append(
            f'- `{capability}`: axes={axes_text}; invariant={invariant}; question={question}'
        )
    return lines


def _render_family_coverage(rows: Sequence[Dict[str, object]]) -> List[str]:
    if not rows:
        return ['No family coverage data was generated.']
    lines = [
        '| Family | Description | Live Capabilities | Used Capabilities | Total Entries |',
        '| --- | --- | --- | --- | --- |',
    ]
    for row in rows:
        lines.append(
            '| `{}` | {} | {} | {} | {} |'.format(
                str(row.get('family') or ''),
                _or_not_applicable(row.get('description')),
                _dict_int(row, 'live_capabilities'),
                _dict_int(row, 'used_capabilities'),
                _dict_int(row, 'total_entries'),
            )
        )
    return lines


def _render_facet_coverage(axes: Sequence[Dict[str, object]]) -> List[str]:
    if not axes or not any(_dict_int(axis, 'entry_count') > 0 for axis in axes):
        return ['No dynamic facet metadata was present in the scanned proposal history.']
    lines = [
        '| Axis | Value | Entries | Capabilities |',
        '| --- | --- | --- | --- |',
    ]
    for axis in axes:
        axis_name = str(axis.get('axis') or '')
        for value_row in _as_dict_list(axis.get('used_values')):
            capabilities = (
                ', '.join(f'`{item}`' for item in _as_string_list(value_row.get('capabilities')))
                or 'none'
            )
            lines.append(
                '| `{}` | `{}` | {} | {} |'.format(
                    axis_name,
                    str(value_row.get('value') or ''),
                    _dict_int(value_row, 'count'),
                    capabilities,
                )
            )
    return lines


def _render_metadata_gaps(rows: Sequence[Dict[str, object]]) -> List[str]:
    if not rows:
        return ['No `change=` metadata gaps were found.']
    return [
        '- `{}` in `{}` ({}) has no `change=` metadata.'.format(
            str(row.get('capability') or ''),
            str(row.get('change_name') or ''),
            str(row.get('state') or ''),
        )
        for row in rows
    ]


def _render_facet_issues(rows: Sequence[Dict[str, object]]) -> List[str]:
    if not rows:
        return ['No invalid facet metadata was recorded.']
    lines: List[str] = []
    for row in rows:
        issues = '; '.join(_as_string_list(row.get('issues'))) or 'unknown facet issue'
        lines.append(
            '- `{}` in `{}` ({}) has facet issues: {}'.format(
                str(row.get('capability') or ''),
                str(row.get('change_name') or ''),
                str(row.get('state') or ''),
                issues,
            )
        )
    return lines


def _render_unresolved_routes(rows: Sequence[Dict[str, object]]) -> List[str]:
    if not rows:
        return ['No unresolved routes were found.']
    rendered: List[str] = []
    for row in rows:
        category = str(row.get('category') or 'unknown')
        rendered.append(
            '- `{}` in `{}` ({}) is classified as `{}`.'.format(
                str(row.get('capability') or ''),
                str(row.get('change_name') or ''),
                str(row.get('state') or ''),
                category,
            )
        )
    return rendered


def _render_topology_health(payload: Mapping[str, object]) -> List[str]:
    no_history = _as_string_list(payload.get('live_capabilities_without_history'))
    active_only = _as_dict_list(payload.get('active_only_capabilities'))
    issue_counts = _as_dict(payload.get('resolution_issue_counts'))
    lines = [
        f'- No-history live capabilities: {len(no_history)}',
        f'- Active-only live capabilities: {len(active_only)}',
        '- Resolution issues: unknown={}, invalid-facets={}'.format(
            _dict_int(issue_counts, 'unknown_routes'),
            _dict_int(issue_counts, 'invalid_facet_entries'),
        ),
    ]
    if no_history:
        lines.append(
            '- No-history capabilities: {}'.format(', '.join(f'`{item}`' for item in no_history))
        )
    if active_only:
        lines.append(
            '- Active-only capabilities: {}'.format(
                ', '.join('`{}`'.format(str(item.get('capability') or '')) for item in active_only)
            )
        )
    return lines
