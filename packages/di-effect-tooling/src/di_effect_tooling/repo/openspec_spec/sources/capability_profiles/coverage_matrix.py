"""OpenSpec capability-profile facet coverage matrix owner.

Responsibility: derive capability-by-facet coverage evidence from profile metadata and the tracked
dynamic facet policy.
Usage: import from capability-profile validation, CLI checks, and owner-focused tests.
Boundary: derived evidence only; live capability ownership remains in specs and facet policy remains
in the dynamic facet registry.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping

from attrs import frozen

from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.model import (
    CapabilityProfile,
)

# ============================================================================
# Public API
# ============================================================================


@frozen
class CapabilityFacetCoverageCell:
    """Derived evidence for one capability and one declared facet axis."""

    axis: str
    values: tuple[str, ...]
    required: bool
    authority_group_indexes: tuple[int, ...]


@frozen
class CapabilityFacetCoverageRow:
    """Derived facet coverage matrix row for one live capability profile."""

    capability: str
    declared_axes: tuple[str, ...]
    cells: tuple[CapabilityFacetCoverageCell, ...]
    missing_required_axes: tuple[str, ...]
    authority_axis_groups: tuple[tuple[str, ...], ...]
    covered_authority_axes: tuple[tuple[str, ...], ...]
    missing_authority_axis_groups: tuple[tuple[str, ...], ...]


def build_capability_facet_coverage_matrix(
    profiles: Mapping[str, CapabilityProfile],
    *,
    required_coverage_axes: Iterable[str],
    authority_axis_groups: Iterable[Iterable[str]],
) -> tuple[CapabilityFacetCoverageRow, ...]:
    """Return a derived capability-by-facet coverage matrix."""
    required_axes = _normalize_axis_tuple(required_coverage_axes)
    authority_groups = tuple(
        group
        for group in (_normalize_axis_tuple(group) for group in authority_axis_groups)
        if group
    )
    return tuple(
        _build_capability_facet_coverage_row(
            entry,
            required_coverage_axes=required_axes,
            authority_axis_groups=authority_groups,
        )
        for entry in sorted(profiles.values(), key=lambda profile: profile.capability)
    )


def capability_facet_coverage_matrix_issues(
    matrix: Iterable[CapabilityFacetCoverageRow],
) -> list[str]:
    """Return validation issues derived from a capability facet coverage matrix."""
    issues: list[str] = []
    for row in matrix:
        issues.extend(
            f'capability `{row.capability}` must declare required coverage axis `{axis}`'
            for axis in row.missing_required_axes
        )
        issues.extend(
            f'capability `{row.capability}` must declare one authority coverage axis from: '
            f'{", ".join(group)}'
            for group in row.missing_authority_axis_groups
        )
    return issues


def count_capability_facet_coverage_gaps(
    matrix: Iterable[CapabilityFacetCoverageRow],
) -> int:
    """Return the number of required-axis and authority-group coverage gaps."""
    return sum(
        len(row.missing_required_axes) + len(row.missing_authority_axis_groups) for row in matrix
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _build_capability_facet_coverage_row(
    profile: CapabilityProfile,
    *,
    required_coverage_axes: tuple[str, ...],
    authority_axis_groups: tuple[tuple[str, ...], ...],
) -> CapabilityFacetCoverageRow:
    declared_axes = _normalize_axis_tuple((*profile.decision_axes, *profile.recommended_facets))
    declared_axis_set = set(declared_axes)
    required_axis_set = set(required_coverage_axes)
    authority_group_lookup = _authority_group_lookup(authority_axis_groups)
    cells = tuple(
        CapabilityFacetCoverageCell(
            axis=axis,
            values=tuple(profile.recommended_facets.get(axis, ())),
            required=axis in required_axis_set,
            authority_group_indexes=authority_group_lookup.get(axis, ()),
        )
        for axis in declared_axes
    )
    covered_authority_axes = tuple(
        tuple(axis for axis in group if axis in declared_axis_set)
        for group in authority_axis_groups
    )
    return CapabilityFacetCoverageRow(
        capability=profile.capability,
        declared_axes=declared_axes,
        cells=cells,
        missing_required_axes=tuple(
            axis for axis in required_coverage_axes if axis not in declared_axis_set
        ),
        authority_axis_groups=authority_axis_groups,
        covered_authority_axes=covered_authority_axes,
        missing_authority_axis_groups=tuple(
            group
            for group, covered_axes in zip(
                authority_axis_groups,
                covered_authority_axes,
                strict=True,
            )
            if not covered_axes
        ),
    )


def _authority_group_lookup(
    authority_axis_groups: tuple[tuple[str, ...], ...],
) -> dict[str, tuple[int, ...]]:
    indexes_by_axis: dict[str, list[int]] = {}
    for index, group in enumerate(authority_axis_groups, start=1):
        for axis in group:
            indexes_by_axis.setdefault(axis, []).append(index)
    return {
        axis: tuple(indexes)
        for axis, indexes in sorted(indexes_by_axis.items(), key=lambda item: item[0])
    }


def _normalize_axis_tuple(raw_axes: Iterable[str]) -> tuple[str, ...]:
    ordered: list[str] = []
    seen: set[str] = set()
    for raw_axis in raw_axes:
        axis = str(raw_axis or '').strip().lower()
        if axis and axis not in seen:
            ordered.append(axis)
            seen.add(axis)
    return tuple(ordered)
