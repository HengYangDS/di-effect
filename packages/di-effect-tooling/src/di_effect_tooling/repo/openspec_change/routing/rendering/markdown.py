"""OpenSpec routing markdown rendering owner.

Responsibility: render machine-readable routing snapshots into stable markdown summaries.
Usage: import from routing snapshot tests and report callers.
Boundary: routing-signal markdown assembly plus owner-local coercion and section rendering helpers.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence

from di_effect_tooling.runtime.shape import optional_text

# ============================================================================
# Types and Constants
# ============================================================================

_MAX_PROPOSAL_PATHS_PER_PRESSURE_ROW = 5
_MAX_PROFILE_REPAIR_CANDIDATE_ROWS = 25

# ============================================================================
# Public API
# ============================================================================


def render_routing_signal_markdown(snapshot: dict[str, object]) -> str:
    """Render one markdown summary for a routing-signal snapshot."""
    summary = _as_dict(snapshot.get('summary'))
    signals = _as_dict_list(snapshot.get('signals'))
    family_coverage = _as_dict_list(snapshot.get('family_coverage'))
    history_gaps = _as_dict(snapshot.get('history_gaps'))
    facet_coverage = _as_dict(snapshot.get('facet_coverage'))
    facet_pressure = _as_dict(snapshot.get('facet_pressure'))
    profile_repair_candidates = _as_dict_list(facet_pressure.get('profile_repair_candidates'))
    facet_issue_inventory = _as_dict(snapshot.get('facet_issue_inventory'))
    facet_issues = _as_dict_list(snapshot.get('facet_issues'))
    topology_health = _as_dict(snapshot.get('topology_health'))
    residual_governance = _as_dict(snapshot.get('residual_governance'))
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
        '- Active invalid facet entries: {}'.format(
            _dict_int(summary, 'active_invalid_facet_entries')
        ),
        '- Archived invalid facet entries: {}'.format(
            _dict_int(summary, 'archived_invalid_facet_entries')
        ),
        '- Entries without `change=`: {}'.format(_dict_int(summary, 'entries_without_change')),
        '- Entries with facets: {}'.format(_dict_int(summary, 'entries_with_facets')),
        '- Facet decision-axis pressure entries: {}'.format(
            _dict_int(summary, 'facet_decision_axis_gap_entries')
        ),
        '- Facet recommendation pressure entries: {}'.format(
            _dict_int(summary, 'facet_recommendation_gap_entries')
        ),
        '- Unused declared facet axes: {}'.format(_dict_int(summary, 'unused_declared_facet_axes')),
        '- Facet profile repair candidates: {}'.format(
            _dict_int(summary, 'facet_profile_repair_candidates')
        ),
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
    lines.extend(['', '## Facet Pressure', ''])
    lines.extend(_render_facet_pressure(facet_pressure))
    lines.extend(['', '## Facet Profile Repair Candidates', ''])
    lines.extend(_render_profile_repair_candidates(profile_repair_candidates))
    lines.extend(['', '## Topology Health', ''])
    lines.extend(_render_topology_health(topology_health))
    lines.extend(['', '## Residual Governance', ''])
    lines.extend(_render_residual_governance(residual_governance))
    lines.extend(['', '## Metadata Gaps', ''])
    lines.extend(_render_metadata_gaps(_as_dict_list(history_gaps.get('entries_without_change'))))
    lines.extend(['', '## Invalid Facet Metadata Inventory', ''])
    lines.extend(_render_facet_issue_inventory(facet_issue_inventory, facet_issues))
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


def _as_dict(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        return {}
    result: dict[str, object] = {}
    for key, item in value.items():
        if isinstance(key, str):
            result[key] = item
    return result


def _as_dict_list(value: object) -> list[dict[str, object]]:
    if not isinstance(value, list):
        return []
    result: list[dict[str, object]] = []
    for item in value:
        if isinstance(item, dict):
            result.append(_as_dict(item))
    return result


def _as_string_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    result: list[str] = []
    for item in value:
        text = str(item or '').strip()
        if text:
            result.append(text)
    return result


def _or_not_applicable(value: object) -> str:
    text = str(value or '').strip()
    return text or 'n/a'


def _render_signal_table(signals: Sequence[dict[str, object]]) -> list[str]:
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


def _render_routing_aids(signals: Sequence[dict[str, object]]) -> list[str]:
    lines: list[str] = []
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


def _render_family_coverage(rows: Sequence[dict[str, object]]) -> list[str]:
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


def _render_facet_coverage(axes: Sequence[dict[str, object]]) -> list[str]:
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


def _render_facet_pressure(payload: Mapping[str, object]) -> list[str]:
    rows = _facet_pressure_rows(payload)
    if not rows:
        return ['No profile facet pressure was recorded.']
    lines = [
        '| Type | Capability | Axis | Value | Entries | Proposal Paths |',
        '| --- | --- | --- | --- | --- | --- |',
    ]
    for row in rows:
        proposal_paths = _render_limited_proposal_paths(row.get('proposal_paths'))
        lines.append(
            '| `{}` | `{}` | `{}` | `{}` | {} | {} |'.format(
                str(row.get('type') or ''),
                _or_not_applicable(row.get('capability')),
                _or_not_applicable(row.get('axis')),
                _or_not_applicable(row.get('value')),
                _dict_int(row, 'entry_count'),
                proposal_paths,
            )
        )
    return lines


def _render_limited_proposal_paths(value: object) -> str:
    proposal_paths = _as_string_list(value)
    if not proposal_paths:
        return 'n/a'
    shown = proposal_paths[:_MAX_PROPOSAL_PATHS_PER_PRESSURE_ROW]
    rendered = ', '.join(f'`{item}`' for item in shown)
    remaining = len(proposal_paths) - len(shown)
    if remaining <= 0:
        return rendered
    return f'{rendered}, ... (+{remaining} more)'


def _render_profile_repair_candidates(rows: Sequence[dict[str, object]]) -> list[str]:
    if not rows:
        return ['No profile repair candidates were recorded.']
    lines = [
        '| Priority | Action | Target | Capability | Axis | Value | Entries | Active | Proposal Paths |',
        '| --- | --- | --- | --- | --- | --- | --- | --- | --- |',
    ]
    shown_rows = rows[:_MAX_PROFILE_REPAIR_CANDIDATE_ROWS]
    for row in shown_rows:
        lines.append(
            '| `{}` | `{}` | `{}` | `{}` | `{}` | `{}` | {} | {} | {} |'.format(
                _or_not_applicable(row.get('priority')),
                _or_not_applicable(row.get('action')),
                _or_not_applicable(row.get('target')),
                _or_not_applicable(row.get('capability')),
                _or_not_applicable(row.get('axis')),
                _or_not_applicable(row.get('value')),
                _dict_int(row, 'entry_count'),
                _dict_int(row, 'active_count'),
                _render_limited_proposal_paths(row.get('proposal_paths')),
            )
        )
    remaining = len(rows) - len(shown_rows)
    if remaining > 0:
        lines.extend(
            [
                '',
                f'Showing first {len(shown_rows)} profile repair candidates; JSON contains {len(rows)} total candidates.',
            ]
        )
    return lines


def _facet_pressure_rows(payload: Mapping[str, object]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for row in _as_dict_list(payload.get('decision_axis_gaps')):
        rows.append({'type': 'decision-axis', 'value': 'n/a', **row})
    for row in _as_dict_list(payload.get('recommendation_gaps')):
        rows.append({'type': 'recommendation', **row})
    for row in _as_dict_list(payload.get('unused_declared_axes')):
        rows.append(
            {
                'type': 'unused-axis',
                'capability': 'n/a',
                'value': 'n/a',
                'entry_count': 0,
                'proposal_paths': [],
                **row,
            }
        )
    return rows


def _render_metadata_gaps(rows: Sequence[dict[str, object]]) -> list[str]:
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


def _render_facet_issues(rows: Sequence[dict[str, object]]) -> list[str]:
    return _render_facet_issue_inventory({}, rows)


def _render_facet_issue_inventory(
    inventory: Mapping[str, object],
    rows: Sequence[dict[str, object]],
) -> list[str]:
    if not rows:
        return ['No active or archived invalid facet metadata was recorded.']
    lines: list[str] = [
        '- Active invalid facet entries: {}'.format(
            _dict_int(inventory, 'active_invalid_facet_entries')
        ),
        '- Archived invalid facet entries: {}'.format(
            _dict_int(inventory, 'archived_invalid_facet_entries')
        ),
        '- Total invalid facet entries: {}'.format(_dict_int(inventory, 'invalid_facet_entries')),
    ]
    for row in rows:
        issues = '; '.join(_as_string_list(row.get('issues'))) or 'unknown facet issue'
        state = str(row.get('state') or '')
        handling = (
            'active repair pressure' if state == 'active' else 'archived diagnostic inventory'
        )
        lines.append(
            '- `{}` in `{}` ({}; {}) has invalid facet metadata: {}'.format(
                str(row.get('capability') or ''),
                str(row.get('change_name') or ''),
                state,
                handling,
                issues,
            )
        )
    return lines


def _render_unresolved_routes(rows: Sequence[dict[str, object]]) -> list[str]:
    if not rows:
        return ['No unresolved routes were found.']
    rendered: list[str] = []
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


def _render_topology_health(payload: Mapping[str, object]) -> list[str]:
    no_history = _as_string_list(payload.get('live_capabilities_without_history'))
    active_only = _as_dict_list(payload.get('active_only_capabilities'))
    issue_counts = _as_dict(payload.get('resolution_issue_counts'))
    facet_pressure_counts = _as_dict(payload.get('facet_pressure_counts'))
    lines = [
        f'- No-history live capabilities: {len(no_history)}',
        f'- Active-only live capabilities: {len(active_only)}',
        '- Resolution issues: unknown={}, active-invalid-facets={}, '
        'archived-invalid-facets={}, total-invalid-facets={}'.format(
            _dict_int(issue_counts, 'unknown_routes'),
            _dict_int(issue_counts, 'active_invalid_facet_entries'),
            _dict_int(issue_counts, 'archived_invalid_facet_entries'),
            _dict_int(issue_counts, 'invalid_facet_entries'),
        ),
        '- Facet pressure: decision-axis={}, recommendation={}, unused-axes={}'.format(
            _dict_int(facet_pressure_counts, 'decision_axis_gaps'),
            _dict_int(facet_pressure_counts, 'recommendation_gaps'),
            _dict_int(facet_pressure_counts, 'unused_declared_axes'),
        ),
        '- Profile repair candidates: {}'.format(
            _dict_int(facet_pressure_counts, 'profile_repair_candidates')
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


def _render_residual_governance(payload: Mapping[str, object]) -> list[str]:
    if not payload:
        return ['No residual governance metadata was recorded.']
    archive = _as_dict(payload.get('archive_facet_metadata'))
    adoption = _as_dict(payload.get('live_capability_adoption'))
    repair = _as_dict(payload.get('profile_repair_state'))
    no_history = _as_string_list(adoption.get('capabilities_without_history'))
    lines = [
        '- Archived invalid facet entries: {} ({})'.format(
            _dict_int(archive, 'archived_invalid_facet_entries'),
            str(archive.get('handling') or 'unspecified'),
        ),
        '- Active invalid facet entries: {}'.format(
            _dict_int(archive, 'active_invalid_facet_entries')
        ),
        '- No-history live capabilities: {} ({})'.format(
            _dict_int(adoption, 'count'),
            str(adoption.get('handling') or 'unspecified'),
        ),
        '- Profile repair candidates: {} ({})'.format(
            _dict_int(repair, 'profile_repair_candidates'),
            str(repair.get('handling') or 'unspecified'),
        ),
        '- Unresolved routes: {}'.format(_dict_int(repair, 'unresolved_routes')),
    ]
    if no_history:
        lines.append(
            '- Adoption-signal capabilities: {}'.format(
                ', '.join(f'`{item}`' for item in no_history)
            )
        )
    return lines
