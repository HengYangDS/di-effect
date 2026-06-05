"""OpenSpec profile-repair plan projection owner.

Responsibility: convert routing-signal profile repair candidates into a bounded maintenance plan.
Usage: import from the profile-repair CLI and focused tests.
Boundary: pure payload shaping and Markdown rendering; no filesystem or profile mutation.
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

DEFAULT_MAX_MARKDOWN_CANDIDATES = 25
PRIORITY_ORDER = ('active', 'high-history', 'repeated-history', 'single-history', 'unused-axis')
_PRIORITY_RANK = {priority: index for index, priority in enumerate(PRIORITY_ORDER)}
_MAX_PROPOSAL_PATHS_PER_ROW = 5

# ============================================================================
# Public API
# ============================================================================


def build_profile_repair_plan(
    routing_snapshot: Mapping[str, object],
    *,
    max_markdown_candidates: int = DEFAULT_MAX_MARKDOWN_CANDIDATES,
) -> dict[str, object]:
    """Build one read-only profile repair plan from a routing-signal snapshot."""
    candidates = _annotated_candidates(routing_snapshot)
    priority_groups = _priority_groups(candidates)
    warnings = _warning_rows(priority_groups)
    return {
        'summary': {
            'total_candidates': len(candidates),
            'active_pressure_candidates': _priority_count(priority_groups, 'active'),
            'high_history_candidates': _priority_count(priority_groups, 'high-history'),
            'repeated_history_candidates': _priority_count(priority_groups, 'repeated-history'),
            'single_history_candidates': _priority_count(priority_groups, 'single-history'),
            'unused_axis_candidates': _priority_count(priority_groups, 'unused-axis'),
            'warning_count': len(warnings),
            'max_markdown_candidates': max(0, int(max_markdown_candidates)),
        },
        'warnings': warnings,
        'priority_groups': priority_groups,
        'candidates': candidates,
    }


def render_profile_repair_plan_markdown(plan: Mapping[str, object]) -> str:
    """Render one profile repair plan as Markdown."""
    summary = _as_dict(plan.get('summary'))
    warnings = _as_dict_list(plan.get('warnings'))
    candidates = _as_dict_list(plan.get('candidates'))
    max_candidates = _dict_int(summary, 'max_markdown_candidates')
    shown = candidates[:max_candidates] if max_candidates > 0 else []
    lines = [
        '# OpenSpec Profile Repair Plan',
        '',
        '- Total candidates: {}'.format(_dict_int(summary, 'total_candidates')),
        '- Active pressure candidates: {}'.format(_dict_int(summary, 'active_pressure_candidates')),
        '- High-history candidates: {}'.format(_dict_int(summary, 'high_history_candidates')),
        '- Repeated-history candidates: {}'.format(
            _dict_int(summary, 'repeated_history_candidates')
        ),
        '- Single-history candidates: {}'.format(_dict_int(summary, 'single_history_candidates')),
        '- Unused-axis candidates: {}'.format(_dict_int(summary, 'unused_axis_candidates')),
        '- Warning-only gate entries: {}'.format(_dict_int(summary, 'warning_count')),
        '',
        '## Warning-Only Gates',
        '',
    ]
    if warnings:
        lines.extend(
            '- `{}`: {}'.format(str(row.get('code') or ''), _or_not_applicable(row.get('message')))
            for row in warnings
        )
    else:
        lines.append('No warning-only gate entries were recorded.')
    lines.extend(
        [
            '',
            '## Candidate Queue',
            '',
            '| Priority | Action | SSOT Path | Capability | Axis | Value | Entries | Active | Next Step | Evidence |',
            '| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |',
        ]
    )
    for row in shown:
        lines.append(
            '| `{}` | `{}` | `{}` | `{}` | `{}` | `{}` | {} | {} | {} | {} |'.format(
                _or_not_applicable(row.get('priority')),
                _or_not_applicable(row.get('action')),
                _or_not_applicable(row.get('ssot_path')),
                _or_not_applicable(row.get('capability')),
                _or_not_applicable(row.get('axis')),
                _or_not_applicable(row.get('value')),
                _dict_int(row, 'entry_count'),
                _dict_int(row, 'active_count'),
                _or_not_applicable(row.get('next_step')),
                _render_limited_paths(row.get('proposal_paths')),
            )
        )
    if not shown:
        lines.append('| `n/a` | `n/a` | `n/a` | `n/a` | `n/a` | `n/a` | 0 | 0 | n/a | n/a |')
    remaining = len(candidates) - len(shown)
    if remaining > 0:
        lines.extend(
            [
                '',
                f'Showing first {len(shown)} profile repair candidates; JSON contains {len(candidates)} total candidates.',
            ]
        )
    return '\n'.join(lines).rstrip() + '\n'


# ============================================================================
# Private Helpers
# ============================================================================


def _annotated_candidates(routing_snapshot: Mapping[str, object]) -> list[dict[str, object]]:
    facet_pressure = _as_dict(routing_snapshot.get('facet_pressure'))
    rows = _as_dict_list(facet_pressure.get('profile_repair_candidates'))
    candidates = [_annotated_candidate(row) for row in rows]
    candidates.sort(key=_candidate_sort_key)
    return candidates


def _annotated_candidate(row: Mapping[str, object]) -> dict[str, object]:
    action = str(row.get('action') or '').strip()
    capability = optional_text(row.get('capability'))
    axis = optional_text(row.get('axis'))
    value = optional_text(row.get('value'))
    return {
        **dict(row),
        'priority': str(row.get('priority') or '').strip() or 'single-history',
        'action': action,
        'target': str(row.get('target') or '').strip(),
        'capability': capability,
        'axis': axis,
        'value': value,
        'entry_count': _dict_int(row, 'entry_count'),
        'active_count': _dict_int(row, 'active_count'),
        'archived_count': _dict_int(row, 'archived_count'),
        'changes': _as_string_list(row.get('changes')),
        'proposal_paths': _as_string_list(row.get('proposal_paths')),
        'ssot_path': _candidate_ssot_path(action, capability),
        'next_step': _candidate_next_step(action),
    }


def _candidate_ssot_path(action: str, capability: str | None) -> str:
    if action in {'review_decision_axis', 'review_recommended_facet'} and capability:
        return f'openspec/specs/{capability}/capability.toml'
    if action == 'review_facet_axis_retention':
        return '.config/tooling/repo/openspec_dynamic_facets.toml'
    return 'n/a'


def _candidate_next_step(action: str) -> str:
    if action == 'review_decision_axis':
        return 'Review whether the capability profile should add the axis to decision_axes.'
    if action == 'review_recommended_facet':
        return 'Review whether the capability profile should recommend the facet value.'
    if action == 'review_facet_axis_retention':
        return 'Review whether to keep, document, or remove the unused facet axis.'
    return 'Review the candidate and decide whether an OpenSpec change is warranted.'


def _priority_groups(candidates: Sequence[Mapping[str, object]]) -> list[dict[str, object]]:
    groups: list[dict[str, object]] = []
    for priority in PRIORITY_ORDER:
        rows = [dict(row) for row in candidates if row.get('priority') == priority]
        if rows:
            groups.append({'priority': priority, 'count': len(rows), 'candidates': rows})
    return groups


def _warning_rows(priority_groups: Sequence[Mapping[str, object]]) -> list[dict[str, object]]:
    warnings: list[dict[str, object]] = []
    active = _priority_count(priority_groups, 'active')
    high_history = _priority_count(priority_groups, 'high-history')
    unused_axis = _priority_count(priority_groups, 'unused-axis')
    if active:
        warnings.append(
            {
                'code': 'active_profile_pressure',
                'count': active,
                'message': (
                    'Active proposal history contains profile pressure; review before closeout.'
                ),
            }
        )
    if high_history:
        warnings.append(
            {
                'code': 'high_history_profile_pressure',
                'count': high_history,
                'message': 'High-history profile pressure candidates should be triaged.',
            }
        )
    if unused_axis:
        warnings.append(
            {
                'code': 'unused_declared_facet_axes',
                'count': unused_axis,
                'message': 'Declared facet axes with no proposal usage should be reviewed.',
            }
        )
    return warnings


def _priority_count(priority_groups: Sequence[Mapping[str, object]], priority: str) -> int:
    for group in priority_groups:
        if group.get('priority') == priority:
            return _dict_int(group, 'count')
    return 0


def _candidate_sort_key(row: Mapping[str, object]) -> tuple[object, ...]:
    priority = str(row.get('priority') or '')
    return (
        _PRIORITY_RANK.get(priority, 99),
        -_dict_int(row, 'entry_count'),
        str(row.get('action') or ''),
        str(row.get('capability') or ''),
        str(row.get('axis') or ''),
        str(row.get('value') or ''),
    )


def _render_limited_paths(value: object) -> str:
    paths = _as_string_list(value)
    if not paths:
        return 'n/a'
    shown = paths[:_MAX_PROPOSAL_PATHS_PER_ROW]
    rendered = ', '.join(f'`{item}`' for item in shown)
    remaining = len(paths) - len(shown)
    if remaining <= 0:
        return rendered
    return f'{rendered}, ... (+{remaining} more)'


def _as_dict(value: object) -> dict[str, object]:
    if not isinstance(value, dict):
        return {}
    return {key: item for key, item in value.items() if isinstance(key, str)}


def _as_dict_list(value: object) -> list[dict[str, object]]:
    if not isinstance(value, list):
        return []
    return [_as_dict(item) for item in value if isinstance(item, dict)]


def _as_string_list(value: object) -> list[str]:
    if not isinstance(value, (list, tuple)):
        return []
    return [text for item in value if (text := str(item or '').strip())]


def _or_not_applicable(value: object) -> str:
    text = str(value or '').strip()
    return text or 'n/a'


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
