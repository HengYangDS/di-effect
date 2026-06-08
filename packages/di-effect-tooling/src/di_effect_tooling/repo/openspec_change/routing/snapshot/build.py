"""OpenSpec routing snapshot build owner.

Responsibility: load live routing context, accumulate routing entry diagnostics, and shape the canonical routing-signal snapshot payload.
Usage: import from routing signal CLI/reporting surfaces and owner-focused tests.
Boundary: one semantic owner for snapshot construction; signal rows and accumulators are owner-local state, and rendered markdown stays external.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping
from collections.abc import Sequence
from pathlib import Path
from typing import cast

from attrs import define
from attrs import field
from attrs import frozen

from di_effect_tooling.repo.openspec_change.metadata.capabilities import (
    MODIFIED_CAPABILITIES_SECTION,
)
from di_effect_tooling.repo.openspec_change.routing.entries.model import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing.entries.reading import (
    read_change_routing_entries,
)
from di_effect_tooling.repo.openspec_change.routing.snapshot.facet_axes import FacetValueUsage
from di_effect_tooling.repo.openspec_change.routing.snapshot.facet_axes import build_facet_axes
from di_effect_tooling.repo.openspec_change.routing.snapshot.facet_pressure import (
    FacetPressureAccumulator,
)
from di_effect_tooling.repo.openspec_change.routing.snapshot.facet_pressure import (
    build_facet_pressure_payload,
)
from di_effect_tooling.repo.openspec_change.routing.snapshot.facet_pressure import (
    record_facet_pressure,
)
from di_effect_tooling.repo.openspec_change.surface.changed import ACTIVE_CHANGE_STATE
from di_effect_tooling.repo.openspec_change.surface.changed import active_change_dirs
from di_effect_tooling.repo.openspec_change.surface.changed import archived_change_dirs
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.families import (
    load_capability_families,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.families import (
    load_capability_family_catalog,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.profiles import (
    load_openspec_capability_profiles,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.validation import (
    validate_capability_profiles,
)
from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.loading import (
    load_dynamic_facet_axes,
)
from di_effect_tooling.repo.openspec_spec.sources.taxonomy.reading import (
    read_live_capability_catalog,
)
from di_effect_tooling.runtime.shape import optional_text

# ============================================================================
# Public API
# ============================================================================


@frozen
class RoutingSignal:
    """Immutable advisory signal for one live capability."""

    capability: str
    family: str | None
    owner_object: str | None
    primary_invariant: str | None
    routing_question: str | None
    decision_axes: tuple[str, ...]
    active_count: int
    archived_count: int
    total_count: int
    last_seen_change: str | None
    last_seen_state: str | None
    last_seen_proposal_path: str | None


@frozen
class RoutingSnapshotBuildContext:
    """Preloaded live inputs for routing snapshot construction."""

    live_catalog: Mapping[str, str]
    family_catalog: Mapping[str, object]
    families: tuple[str, ...]
    profiles: Mapping[str, object]
    facet_registry: Mapping[str, tuple[str, ...]]
    accumulators: dict[str, '_RoutingAccumulator']


def build_routing_accumulators(
    live_catalog: Mapping[str, str],
    profiles: Mapping[str, object],
) -> dict[str, '_RoutingAccumulator']:
    """Create empty accumulators for all live capabilities."""
    accumulators: dict[str, _RoutingAccumulator] = {}
    for capability in sorted(live_catalog):
        entry = profiles.get(capability)
        accumulators[capability] = _RoutingAccumulator(
            capability=capability,
            family=_profile_text(entry, 'family'),
            owner_object=_profile_text(entry, 'owner_object'),
            primary_invariant=_profile_text(entry, 'primary_invariant'),
            routing_question=_profile_text(entry, 'routing_question'),
            decision_axes=_profile_tuple(entry, 'decision_axes'),
        )
    return accumulators


def load_routing_snapshot_build_context(root: Path) -> RoutingSnapshotBuildContext:
    """Load and validate live inputs for one routing snapshot build."""
    live_catalog = read_live_capability_catalog(root)
    profiles = load_openspec_capability_profiles(root)
    family_catalog = load_capability_family_catalog(root)
    profile_issues = validate_capability_profiles(
        profiles,
        family_catalog=family_catalog,
        live_capabilities=live_catalog,
        root=root,
    )
    if profile_issues:
        raise ValueError('; '.join(sorted(profile_issues)))
    return RoutingSnapshotBuildContext(
        live_catalog=live_catalog,
        family_catalog=family_catalog,
        families=tuple(sorted(family_catalog)) or load_capability_families(root),
        profiles=profiles,
        facet_registry=load_dynamic_facet_axes(),
        accumulators=build_routing_accumulators(live_catalog, profiles),
    )


def build_routing_signal_snapshot(root: Path) -> dict[str, object]:
    """Build advisory routing signals from the live taxonomy and proposal history."""
    context = load_routing_snapshot_build_context(root)
    routing_entries = read_change_routing_entries(root)
    snapshot, facet_counts = _collect_routing_snapshot(
        routing_entries,
        accumulators=context.accumulators,
        facet_registry=context.facet_registry,
        profiles=context.profiles,
    )
    signals = tuple(
        accumulator.freeze_signal()
        for capability, accumulator in sorted(context.accumulators.items())
    )
    family_coverage = _build_family_coverage(
        signals,
        families=context.families,
        family_catalog=context.family_catalog,
    )
    facet_axes = build_facet_axes(
        facet_counts,
        context.facet_registry,
        profiles=context.profiles,
    )
    facet_pressure = _build_facet_pressure(
        snapshot,
        facet_axes=facet_axes,
    )
    topology_health = _build_topology_health(
        signals,
        invalid_facet_entries=snapshot.invalid_facet_entries,
        unresolved_routes=snapshot.unresolved_routes,
        facet_pressure=facet_pressure,
    )
    residual_governance = _build_residual_governance(
        signals,
        invalid_facet_entries=snapshot.invalid_facet_entries,
        unresolved_routes=snapshot.unresolved_routes,
        facet_pressure=facet_pressure,
    )
    summary = _build_routing_snapshot_summary(
        root,
        signals=signals,
        routing_entries=routing_entries,
        snapshot=snapshot,
        accumulators=context.accumulators,
        facet_axes=facet_axes,
        facet_pressure=facet_pressure,
        families=context.families,
        family_coverage=family_coverage,
        live_catalog=context.live_catalog,
    )
    return _build_routing_snapshot_payload(
        signals=signals,
        snapshot=snapshot,
        summary=summary,
        family_coverage=family_coverage,
        facet_axes=facet_axes,
        facet_pressure=facet_pressure,
        topology_health=topology_health,
        residual_governance=residual_governance,
    )


# ============================================================================
# Private Helpers
# ============================================================================


@define
class _RoutingAccumulator:
    capability: str
    family: str | None
    owner_object: str | None
    primary_invariant: str | None
    routing_question: str | None
    decision_axes: tuple[str, ...] = ()
    active_count: int = 0
    archived_count: int = 0
    total_count: int = 0
    last_seen_change: str | None = None
    last_seen_state: str | None = None
    last_seen_proposal_path: str | None = None

    def record(self, entry: ChangeRoutingEntry) -> None:
        """Update this accumulator from one normalized routing entry."""
        if entry.state == ACTIVE_CHANGE_STATE:
            self.active_count += 1
        else:
            self.archived_count += 1
        self.total_count += 1
        if _is_later_entry(entry, self):
            self.last_seen_change = entry.change_name
            self.last_seen_state = entry.state
            self.last_seen_proposal_path = entry.proposal_path

    def freeze_signal(self) -> RoutingSignal:
        """Freeze this accumulator into one immutable routing signal row."""
        return RoutingSignal(
            capability=self.capability,
            family=self.family,
            owner_object=self.owner_object,
            primary_invariant=self.primary_invariant,
            routing_question=self.routing_question,
            decision_axes=self.decision_axes,
            active_count=self.active_count,
            archived_count=self.archived_count,
            total_count=self.total_count,
            last_seen_change=self.last_seen_change,
            last_seen_state=self.last_seen_state,
            last_seen_proposal_path=self.last_seen_proposal_path,
        )


@define
class _RoutingSnapshotAccumulator:
    unresolved_routes: list[dict[str, object]] = field(factory=list)
    missing_change_entries: list[dict[str, object]] = field(factory=list)
    invalid_facet_entries: list[dict[str, object]] = field(factory=list)
    facet_pressure: FacetPressureAccumulator = field(factory=FacetPressureAccumulator)
    entries_without_change: int = 0
    entries_with_facets: int = 0


def _is_later_entry(
    entry: ChangeRoutingEntry,
    accumulator: _RoutingAccumulator,
) -> bool:
    current_state = accumulator.last_seen_state
    current_change = accumulator.last_seen_change
    if current_state is None or current_change is None:
        return True
    entry_rank = 1 if entry.state == ACTIVE_CHANGE_STATE else 0
    current_rank = 1 if current_state == ACTIVE_CHANGE_STATE else 0
    if entry_rank != current_rank:
        return entry_rank > current_rank
    return entry.change_name > current_change


def _profile_text(entry: object, field: str) -> str | None:
    value = getattr(entry, field, None)
    return optional_text(value)


def _profile_tuple(entry: object, field: str) -> tuple[str, ...]:
    value = getattr(entry, field, ())
    if not isinstance(value, tuple):
        return ()
    return tuple(str(item).strip() for item in value if str(item).strip())


def _collect_routing_snapshot(
    routing_entries: Sequence[ChangeRoutingEntry],
    *,
    accumulators: Mapping[str, _RoutingAccumulator],
    facet_registry: Mapping[str, tuple[str, ...]],
    profiles: Mapping[str, object] | None = None,
) -> tuple[_RoutingSnapshotAccumulator, dict[str, dict[str, FacetValueUsage]]]:
    facet_counts: dict[str, dict[str, FacetValueUsage]] = {axis: {} for axis in facet_registry}
    snapshot = _RoutingSnapshotAccumulator()
    resolved_profiles = {} if profiles is None else profiles
    for entry in routing_entries:
        _record_routing_entry(
            entry,
            snapshot=snapshot,
            accumulators=accumulators,
            facet_counts=facet_counts,
            profiles=resolved_profiles,
        )
    return snapshot, facet_counts


def _record_routing_entry(
    entry: ChangeRoutingEntry,
    *,
    snapshot: _RoutingSnapshotAccumulator,
    accumulators: Mapping[str, _RoutingAccumulator],
    facet_counts: dict[str, dict[str, FacetValueUsage]],
    profiles: Mapping[str, object],
) -> None:
    if entry.section == MODIFIED_CAPABILITIES_SECTION and not entry.change:
        snapshot.entries_without_change += 1
        snapshot.missing_change_entries.append(_missing_change_entry(entry))
    if entry.facet_issues:
        snapshot.invalid_facet_entries.append(_invalid_facet_entry(entry))
    normalized_capability = entry.normalized_capability
    if normalized_capability is None:
        _record_unresolved_route(entry, snapshot=snapshot)
        return
    accumulators[normalized_capability].record(entry)
    if entry.dynamic_facets:
        snapshot.entries_with_facets += 1
    _update_facet_counts(facet_counts, entry, normalized_capability)
    record_facet_pressure(
        entry,
        snapshot.facet_pressure,
        capability=normalized_capability,
        profile=profiles.get(normalized_capability),
    )


def _record_unresolved_route(
    entry: ChangeRoutingEntry,
    *,
    snapshot: _RoutingSnapshotAccumulator,
) -> None:
    snapshot.unresolved_routes.append(_unresolved_route_entry(entry))


def _update_facet_counts(
    facet_counts: dict[str, dict[str, FacetValueUsage]],
    entry: ChangeRoutingEntry,
    capability: str,
) -> None:
    for axis, values in entry.dynamic_facets.items():
        axis_bucket = facet_counts.setdefault(axis, {})
        for value in values:
            usage = axis_bucket.setdefault(value, FacetValueUsage())
            usage.count += 1
            usage.capabilities.add(capability)


def _missing_change_entry(entry: ChangeRoutingEntry) -> dict[str, object]:
    return {
        'change_name': entry.change_name,
        'state': entry.state,
        'capability': entry.capability,
        'normalized_capability': entry.normalized_capability,
        'primary_invariant': entry.primary_invariant,
        'proposal_path': entry.proposal_path,
    }


def _unresolved_route_entry(entry: ChangeRoutingEntry) -> dict[str, object]:
    return {
        'category': entry.route_resolution or 'unknown_live_capability',
        'change_name': entry.change_name,
        'state': entry.state,
        'section': entry.section,
        'capability': entry.capability,
        'proposal_path': entry.proposal_path,
    }


def _invalid_facet_entry(entry: ChangeRoutingEntry) -> dict[str, object]:
    return {
        'change_name': entry.change_name,
        'state': entry.state,
        'section': entry.section,
        'capability': entry.capability,
        'normalized_capability': entry.normalized_capability,
        'proposal_path': entry.proposal_path,
        'issues': list(entry.facet_issues),
    }


def _build_family_coverage(
    signals: Sequence[RoutingSignal],
    *,
    families: Sequence[str],
    family_catalog: Mapping[str, object],
) -> list[dict[str, object]]:
    grouped: dict[str, list[RoutingSignal]] = {name: [] for name in families}
    for signal in signals:
        family = signal.family or 'unclassified'
        grouped.setdefault(family, []).append(signal)
    rows: list[dict[str, object]] = []
    for family in sorted(grouped):
        items = grouped[family]
        rows.append(
            {
                'family': family,
                'description': optional_text(
                    getattr(family_catalog.get(family), 'description', None)
                ),
                'live_capabilities': len(items),
                'used_capabilities': sum(1 for item in items if item.total_count > 0),
                'total_entries': sum(item.total_count for item in items),
            }
        )
    return rows


def _build_facet_pressure(
    snapshot: _RoutingSnapshotAccumulator,
    *,
    facet_axes: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    return build_facet_pressure_payload(snapshot.facet_pressure, facet_axes=facet_axes)


def _build_topology_health(
    signals: Sequence[RoutingSignal],
    *,
    invalid_facet_entries: Sequence[dict[str, object]],
    unresolved_routes: Sequence[dict[str, object]],
    facet_pressure: Mapping[str, object],
) -> dict[str, object]:
    no_history = [signal.capability for signal in signals if signal.total_count == 0]
    active_invalid_count, archived_invalid_count = _invalid_facet_lifecycle_counts(
        invalid_facet_entries
    )
    active_only = [
        {
            'capability': signal.capability,
            'active_count': signal.active_count,
            'archived_count': signal.archived_count,
        }
        for signal in signals
        if signal.active_count > 0 and signal.archived_count == 0
    ]
    return {
        'live_capabilities_without_history': no_history,
        'active_only_capabilities': active_only,
        'resolution_issue_counts': {
            'unknown_routes': len(unresolved_routes),
            'invalid_facet_entries': len(invalid_facet_entries),
            'active_invalid_facet_entries': active_invalid_count,
            'archived_invalid_facet_entries': archived_invalid_count,
        },
        'facet_pressure_counts': {
            'decision_axis_gaps': len(_dict_list(facet_pressure.get('decision_axis_gaps'))),
            'recommendation_gaps': len(_dict_list(facet_pressure.get('recommendation_gaps'))),
            'unused_declared_axes': len(_dict_list(facet_pressure.get('unused_declared_axes'))),
            'profile_repair_candidates': len(
                _dict_list(facet_pressure.get('profile_repair_candidates'))
            ),
        },
    }


def _build_residual_governance(
    signals: Sequence[RoutingSignal],
    *,
    invalid_facet_entries: Sequence[dict[str, object]],
    unresolved_routes: Sequence[dict[str, object]],
    facet_pressure: Mapping[str, object],
) -> dict[str, object]:
    active_invalid_count, archived_invalid_count = _invalid_facet_lifecycle_counts(
        invalid_facet_entries
    )
    no_history = [signal.capability for signal in signals if signal.total_count == 0]
    return {
        'archive_facet_metadata': {
            'archived_invalid_facet_entries': archived_invalid_count,
            'active_invalid_facet_entries': active_invalid_count,
            'handling': 'preserve-archive-text',
            'ssot': '.config/tooling/repo/openspec_dynamic_facets.toml',
        },
        'live_capability_adoption': {
            'capabilities_without_history': no_history,
            'count': len(no_history),
            'handling': 'adoption-signal',
            'ssot': 'openspec/specs/<capability>/spec.md',
        },
        'profile_repair_state': {
            'profile_repair_candidates': len(
                _dict_list(facet_pressure.get('profile_repair_candidates'))
            ),
            'unresolved_routes': len(unresolved_routes),
            'handling': 'separate-from-residual-governance',
        },
    }


def _build_signal_payload(signal: RoutingSignal) -> dict[str, object]:
    return {
        'capability': signal.capability,
        'family': signal.family,
        'owner_object': signal.owner_object,
        'primary_invariant': signal.primary_invariant,
        'routing_question': signal.routing_question,
        'decision_axes': list(signal.decision_axes),
        'active_count': signal.active_count,
        'archived_count': signal.archived_count,
        'total_count': signal.total_count,
        'last_seen_change': signal.last_seen_change,
        'last_seen_state': signal.last_seen_state,
        'last_seen_proposal_path': signal.last_seen_proposal_path,
    }


def _build_routing_snapshot_summary(
    root: Path,
    *,
    signals: Sequence[RoutingSignal],
    routing_entries: Sequence[object],
    snapshot: _RoutingSnapshotAccumulator,
    accumulators: Mapping[str, _RoutingAccumulator],
    facet_axes: Sequence[dict[str, object]],
    facet_pressure: Mapping[str, object],
    families: Sequence[str],
    family_coverage: Sequence[dict[str, object]],
    live_catalog: Mapping[str, str],
) -> dict[str, object]:
    used_live_capabilities = sum(1 for signal in signals if signal.total_count > 0)
    decision_axis_gaps = _dict_list(facet_pressure.get('decision_axis_gaps'))
    recommendation_gaps = _dict_list(facet_pressure.get('recommendation_gaps'))
    unused_declared_axes = _dict_list(facet_pressure.get('unused_declared_axes'))
    profile_repair_candidates = _dict_list(facet_pressure.get('profile_repair_candidates'))
    active_invalid_count, archived_invalid_count = _invalid_facet_lifecycle_counts(
        snapshot.invalid_facet_entries
    )
    return {
        'live_capabilities': len(live_catalog),
        'active_changes_scanned': len(active_change_dirs(root)),
        'archived_changes_scanned': len(archived_change_dirs(root)),
        'proposal_entries_scanned': len(routing_entries),
        'entries_without_change': snapshot.entries_without_change,
        'resolved_entries': sum(signal.total_count for signal in signals),
        'invalid_facet_entries': len(snapshot.invalid_facet_entries),
        'active_invalid_facet_entries': active_invalid_count,
        'archived_invalid_facet_entries': archived_invalid_count,
        'unresolved_routes': len(snapshot.unresolved_routes),
        'used_live_capabilities': used_live_capabilities,
        'unused_live_capabilities': len(accumulators) - used_live_capabilities,
        'entries_with_facets': snapshot.entries_with_facets,
        'facet_axes_declared': len(facet_axes),
        'facet_axes_used': sum(1 for axis in facet_axes if _dict_int(axis, 'entry_count') > 0),
        'facet_decision_axis_gap_entries': _entry_count_sum(decision_axis_gaps),
        'facet_recommendation_gap_entries': _entry_count_sum(recommendation_gaps),
        'unused_declared_facet_axes': len(unused_declared_axes),
        'facet_profile_repair_candidates': len(profile_repair_candidates),
        'families_declared': len(families),
        'families_used': sum(
            1 for item in family_coverage if _dict_int(item, 'used_capabilities') > 0
        ),
    }


def _build_routing_snapshot_payload(
    *,
    signals: Sequence[RoutingSignal],
    snapshot: _RoutingSnapshotAccumulator,
    summary: dict[str, object],
    family_coverage: object,
    facet_axes: object,
    facet_pressure: object,
    topology_health: object,
    residual_governance: object,
) -> dict[str, object]:
    return {
        'summary': summary,
        'signals': [_build_signal_payload(signal) for signal in signals],
        'history_gaps': {
            'live_capabilities_without_history': [
                signal.capability for signal in signals if signal.total_count == 0
            ],
            'entries_without_change': snapshot.missing_change_entries,
        },
        'family_coverage': family_coverage,
        'facet_coverage': {
            'axes': facet_axes,
        },
        'facet_pressure': facet_pressure,
        'facet_issue_inventory': _build_facet_issue_inventory(snapshot.invalid_facet_entries),
        'facet_issues': snapshot.invalid_facet_entries,
        'topology_health': topology_health,
        'residual_governance': residual_governance,
        'unresolved_routes': snapshot.unresolved_routes,
    }


def _build_facet_issue_inventory(
    entries: Sequence[Mapping[str, object]],
) -> dict[str, object]:
    active_invalid_count, archived_invalid_count = _invalid_facet_lifecycle_counts(entries)
    return {
        'active_invalid_facet_entries': active_invalid_count,
        'archived_invalid_facet_entries': archived_invalid_count,
        'invalid_facet_entries': len(entries),
        'detail_key': 'facet_issues',
        'handling': 'active-repair-archived-inventory',
    }


def _invalid_facet_lifecycle_counts(
    entries: Sequence[Mapping[str, object]],
) -> tuple[int, int]:
    active_count = sum(1 for entry in entries if entry.get('state') == ACTIVE_CHANGE_STATE)
    return active_count, len(entries) - active_count


def _dict_list(value: object) -> list[dict[str, object]]:
    if not isinstance(value, list):
        return []
    return [cast('dict[str, object]', item) for item in value if isinstance(item, dict)]


def _entry_count_sum(rows: Sequence[Mapping[str, object]]) -> int:
    return sum(_dict_int(row, 'entry_count') for row in rows)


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
