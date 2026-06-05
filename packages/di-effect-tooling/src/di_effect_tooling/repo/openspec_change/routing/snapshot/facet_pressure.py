"""OpenSpec routing facet-pressure snapshot helpers.

Responsibility: accumulate dynamic-facet pressure against capability profiles and derive repair rows.
Usage: import from the routing snapshot build owner when shaping advisory routing-signal payloads.
Boundary: pure in-memory pressure accounting; no filesystem access and no profile mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence

from attrs import define
from attrs import field

from di_effect_tooling.repo.openspec_change.routing.entries.model import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.surface.changed import ACTIVE_CHANGE_STATE
from di_effect_tooling.runtime.shape import optional_text

# ============================================================================
# Public API
# ============================================================================


@define
class FacetPressureAccumulator:
    """Mutable accumulator for profile pressure observed in routed proposal history."""

    facet_decision_axis_gaps: dict[tuple[str, str], '_FacetPressureUsage'] = field(factory=dict)
    facet_recommendation_gaps: dict[tuple[str, str, str], '_FacetPressureUsage'] = field(
        factory=dict
    )


def record_facet_pressure(
    entry: ChangeRoutingEntry,
    accumulator: FacetPressureAccumulator,
    *,
    capability: str,
    profile: object | None,
) -> None:
    """Record one routed proposal entry against profile facet expectations."""
    if profile is None:
        return
    decision_axes = set(_profile_tuple(profile, 'decision_axes'))
    recommended_facets = _profile_facet_mapping(profile)
    for axis, values in entry.dynamic_facets.items():
        if axis not in decision_axes:
            accumulator.facet_decision_axis_gaps.setdefault(
                (capability, axis),
                _FacetPressureUsage(),
            ).record(entry)
        recommended_values = set(recommended_facets.get(axis, ()))
        for value in values:
            if value not in recommended_values:
                accumulator.facet_recommendation_gaps.setdefault(
                    (capability, axis, value),
                    _FacetPressureUsage(),
                ).record(entry)


def build_facet_pressure_payload(
    accumulator: FacetPressureAccumulator,
    *,
    facet_axes: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    """Build the facet-pressure payload for one routing snapshot."""
    decision_axis_gaps = _decision_axis_gap_rows(accumulator.facet_decision_axis_gaps)
    recommendation_gaps = _recommendation_gap_rows(accumulator.facet_recommendation_gaps)
    unused_declared_axes = _unused_declared_axis_rows(facet_axes)
    return {
        'decision_axis_gaps': decision_axis_gaps,
        'recommendation_gaps': recommendation_gaps,
        'unused_declared_axes': unused_declared_axes,
        'profile_repair_candidates': _profile_repair_candidate_rows(
            decision_axis_gaps=decision_axis_gaps,
            recommendation_gaps=recommendation_gaps,
            unused_declared_axes=unused_declared_axes,
        ),
    }


# ============================================================================
# Private Helpers
# ============================================================================


@define
class _FacetPressureUsage:
    count: int = 0
    active_count: int = 0
    archived_count: int = 0
    changes: set[str] = field(factory=set)
    proposal_paths: set[str] = field(factory=set)

    def record(self, entry: ChangeRoutingEntry) -> None:
        """Record one routed proposal entry for this pressure bucket."""
        self.count += 1
        if entry.state == ACTIVE_CHANGE_STATE:
            self.active_count += 1
        else:
            self.archived_count += 1
        self.changes.add(entry.change_name)
        self.proposal_paths.add(entry.proposal_path)


def _profile_tuple(entry: object, field: str) -> tuple[str, ...]:
    value = getattr(entry, field, ())
    if not isinstance(value, tuple):
        return ()
    return tuple(str(item).strip() for item in value if str(item).strip())


def _profile_facet_mapping(entry: object) -> dict[str, tuple[str, ...]]:
    value = getattr(entry, 'recommended_facets', {})
    if not isinstance(value, dict):
        return {}
    mapping: dict[str, tuple[str, ...]] = {}
    for axis, values in value.items():
        axis_text = str(axis).strip()
        if not axis_text or not isinstance(values, tuple):
            continue
        mapping[axis_text] = tuple(str(item).strip() for item in values if str(item).strip())
    return mapping


def _decision_axis_gap_rows(
    gaps: Mapping[tuple[str, str], _FacetPressureUsage],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for (capability, axis), usage in sorted(gaps.items()):
        rows.append(
            {
                'capability': capability,
                'axis': axis,
                'entry_count': usage.count,
                'active_count': usage.active_count,
                'archived_count': usage.archived_count,
                'changes': sorted(usage.changes),
                'proposal_paths': sorted(usage.proposal_paths),
            }
        )
    return rows


def _recommendation_gap_rows(
    gaps: Mapping[tuple[str, str, str], _FacetPressureUsage],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for (capability, axis, value), usage in sorted(gaps.items()):
        rows.append(
            {
                'capability': capability,
                'axis': axis,
                'value': value,
                'entry_count': usage.count,
                'active_count': usage.active_count,
                'archived_count': usage.archived_count,
                'changes': sorted(usage.changes),
                'proposal_paths': sorted(usage.proposal_paths),
            }
        )
    return rows


def _unused_declared_axis_rows(
    facet_axes: Sequence[Mapping[str, object]],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for axis in facet_axes:
        if _dict_int(axis, 'entry_count') > 0:
            continue
        if _string_sequence(axis.get('profile_capabilities')):
            continue
        axis_name = optional_text(axis.get('axis'))
        if axis_name is None:
            continue
        rows.append(
            {
                'axis': axis_name,
                'allowed_values': list(_string_sequence(axis.get('allowed_values'))),
            }
        )
    return rows


def _profile_repair_candidate_rows(
    *,
    decision_axis_gaps: Sequence[Mapping[str, object]],
    recommendation_gaps: Sequence[Mapping[str, object]],
    unused_declared_axes: Sequence[Mapping[str, object]],
) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for row in decision_axis_gaps:
        rows.append(
            _pressure_repair_candidate(
                row,
                action='review_decision_axis',
                target='capability-profile',
                source='facet_pressure.decision_axis_gaps',
                reason='valid facet axis is used outside the capability decision axes',
            )
        )
    for row in recommendation_gaps:
        rows.append(
            _pressure_repair_candidate(
                row,
                action='review_recommended_facet',
                target='capability-profile',
                source='facet_pressure.recommendation_gaps',
                reason='valid facet value is used outside the capability recommended facets',
            )
        )
    for row in unused_declared_axes:
        rows.append(_unused_axis_repair_candidate(row))
    rows.sort(key=_profile_repair_candidate_sort_key)
    return rows


def _pressure_repair_candidate(
    row: Mapping[str, object],
    *,
    action: str,
    target: str,
    source: str,
    reason: str,
) -> dict[str, object]:
    return {
        'action': action,
        'target': target,
        'priority': _profile_repair_priority(row),
        'capability': optional_text(row.get('capability')),
        'axis': optional_text(row.get('axis')),
        'value': optional_text(row.get('value')),
        'entry_count': _dict_int(row, 'entry_count'),
        'active_count': _dict_int(row, 'active_count'),
        'archived_count': _dict_int(row, 'archived_count'),
        'changes': list(_string_sequence(row.get('changes'))),
        'proposal_paths': list(_string_sequence(row.get('proposal_paths'))),
        'source': source,
        'reason': reason,
    }


def _unused_axis_repair_candidate(row: Mapping[str, object]) -> dict[str, object]:
    return {
        'action': 'review_facet_axis_retention',
        'target': 'facet-registry',
        'priority': 'unused-axis',
        'capability': None,
        'axis': optional_text(row.get('axis')),
        'value': None,
        'entry_count': 0,
        'active_count': 0,
        'archived_count': 0,
        'allowed_values': list(_string_sequence(row.get('allowed_values'))),
        'changes': [],
        'proposal_paths': [],
        'source': 'facet_pressure.unused_declared_axes',
        'reason': 'declared dynamic facet axis has no scanned proposal usage',
    }


def _profile_repair_priority(row: Mapping[str, object]) -> str:
    if _dict_int(row, 'active_count') > 0:
        return 'active'
    entry_count = _dict_int(row, 'entry_count')
    if entry_count >= _PROFILE_REPAIR_HIGH_HISTORY_THRESHOLD:
        return 'high-history'
    if entry_count >= _PROFILE_REPAIR_REPEATED_HISTORY_THRESHOLD:
        return 'repeated-history'
    return 'single-history'


def _profile_repair_candidate_sort_key(row: Mapping[str, object]) -> tuple[object, ...]:
    priority = str(row.get('priority') or '')
    return (
        _PROFILE_REPAIR_PRIORITY_RANK.get(priority, 99),
        -_dict_int(row, 'entry_count'),
        str(row.get('action') or ''),
        str(row.get('capability') or ''),
        str(row.get('axis') or ''),
        str(row.get('value') or ''),
    )


def _string_sequence(value: object) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)):
        return ()
    return tuple(str(item).strip() for item in value if str(item).strip())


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


# ============================================================================
# Module State
# ============================================================================

_PROFILE_REPAIR_HIGH_HISTORY_THRESHOLD = 10
_PROFILE_REPAIR_REPEATED_HISTORY_THRESHOLD = 2
_PROFILE_REPAIR_PRIORITY_RANK = {
    'active': 0,
    'high-history': 1,
    'repeated-history': 2,
    'single-history': 3,
    'unused-axis': 4,
}
