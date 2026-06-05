"""OpenSpec capability-profile validation owner.

Responsibility: validate capability-profile coverage, family alignment, uniqueness, and facet
consistency.
Usage: import from taxonomy reading, capability-profile CLI checks, routing snapshot loading, and
owner-focused tests.
Boundary: capability-profile validation only; live loading and facet-registry loading stay in
sibling owner modules.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Iterable
from collections.abc import Mapping
from pathlib import Path

from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.constants import (
    OPENSPEC_CAPABILITY_FAMILIES_PATH,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.constants import (
    OPENSPEC_CAPABILITY_PROFILE_FILENAME,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.discovery import (
    live_capability_dirs,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.families import (
    load_capability_family_catalog,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.model import (
    CapabilityFamily,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.model import (
    CapabilityProfile,
)
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.profiles import (
    load_openspec_capability_profiles,
)
from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.loading import (
    load_dynamic_facet_axes,
)
from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.loading import (
    load_dynamic_facet_coverage_policy,
)
from di_effect_tooling.repo.runtime.paths.root import repo_root

# ============================================================================
# Public API
# ============================================================================


def validate_capability_profiles(
    profiles: Mapping[str, CapabilityProfile] | None = None,
    *,
    family_catalog: Mapping[str, CapabilityFamily] | None = None,
    live_capabilities: Iterable[str] | None = None,
    facet_axes: Mapping[str, tuple[str, ...]] | None = None,
    required_coverage_axes: Iterable[str] | None = None,
    authority_axis_groups: Iterable[Iterable[str]] | None = None,
    root: Path | None = None,
) -> list[str]:
    """Validate capability-local profile consistency and return issues."""
    resolved_profiles = dict(profiles or load_openspec_capability_profiles(root))
    resolved_family_catalog = dict(family_catalog or load_capability_family_catalog(root))
    resolved_facet_axes = dict(facet_axes or load_dynamic_facet_axes())
    resolved_required_coverage_axes, resolved_authority_axis_groups = (
        _resolve_profile_coverage_policy(
            required_coverage_axes=required_coverage_axes,
            authority_axis_groups=authority_axis_groups,
        )
    )
    issues: list[str] = []
    issues.extend(_validate_family_catalog(resolved_family_catalog))
    issues.extend(
        _validate_local_profile_alignment(
            resolved_profiles,
            live_capabilities=live_capabilities,
            root=root,
        )
    )
    issues.extend(
        _validate_family_alignment(
            resolved_profiles,
            family_catalog=resolved_family_catalog,
        )
    )
    issues.extend(_validate_owner_tuple_uniqueness(resolved_profiles))
    issues.extend(_validate_routing_question_uniqueness(resolved_profiles))
    issues.extend(
        _validate_decision_axes(
            resolved_profiles,
            facet_axes=resolved_facet_axes,
        )
    )
    issues.extend(
        _validate_recommended_facets(
            resolved_profiles,
            facet_axes=resolved_facet_axes,
        )
    )
    issues.extend(
        _validate_profile_coverage(
            resolved_profiles,
            required_coverage_axes=resolved_required_coverage_axes,
            authority_axis_groups=resolved_authority_axis_groups,
        )
    )
    return issues


# ============================================================================
# Private Helpers
# ============================================================================


def _validate_local_profile_alignment(
    profiles: Mapping[str, CapabilityProfile],
    *,
    live_capabilities: Iterable[str] | None,
    root: Path | None,
) -> list[str]:
    if live_capabilities is None:
        resolved_root = (root or repo_root()).resolve()
        live = {child.name for child in live_capability_dirs(resolved_root)}
    else:
        live = {str(item).strip() for item in live_capabilities if str(item).strip()}
    profile_names = set(profiles)
    issues: list[str] = []
    for capability in sorted(live - profile_names):
        issues.append(
            f'live capability `{capability}` is missing sibling `{OPENSPEC_CAPABILITY_PROFILE_FILENAME}`'
        )
    for capability in sorted(profile_names - live):
        issues.append(f'capability profile `{capability}` has no live spec owner')
    return issues


def _resolve_profile_coverage_policy(
    *,
    required_coverage_axes: Iterable[str] | None,
    authority_axis_groups: Iterable[Iterable[str]] | None,
) -> tuple[tuple[str, ...], tuple[tuple[str, ...], ...]]:
    if required_coverage_axes is None or authority_axis_groups is None:
        coverage_policy = load_dynamic_facet_coverage_policy()
        default_required_axes = coverage_policy.required_axes
        default_authority_axis_groups = coverage_policy.authority_axis_groups
    else:
        default_required_axes = ()
        default_authority_axis_groups = ()
    resolved_required_axes = tuple(
        required_coverage_axes if required_coverage_axes is not None else default_required_axes
    )
    resolved_authority_groups = tuple(
        tuple(group)
        for group in (
            authority_axis_groups
            if authority_axis_groups is not None
            else default_authority_axis_groups
        )
    )
    return resolved_required_axes, resolved_authority_groups


def _validate_family_catalog(
    family_catalog: Mapping[str, CapabilityFamily],
) -> list[str]:
    if family_catalog:
        return []
    return [
        f'tracked capability family catalog is missing: `{OPENSPEC_CAPABILITY_FAMILIES_PATH.as_posix()}`'
    ]


def _validate_family_alignment(
    profiles: Mapping[str, CapabilityProfile],
    *,
    family_catalog: Mapping[str, CapabilityFamily],
) -> list[str]:
    issues: list[str] = []
    declared_families = set(family_catalog)
    used_families = {entry.family for entry in profiles.values()}
    for entry in profiles.values():
        if entry.family not in declared_families:
            issues.append(f'capability `{entry.capability}` uses unknown family `{entry.family}`')
    for family in sorted(declared_families - used_families):
        issues.append(f'capability family `{family}` is declared but unused')
    return issues


def _validate_decision_axes(
    profiles: Mapping[str, CapabilityProfile],
    *,
    facet_axes: Mapping[str, tuple[str, ...]],
) -> list[str]:
    issues: list[str] = []
    allowed_axes = set(facet_axes)
    for entry in profiles.values():
        if not entry.decision_axes:
            issues.append(
                f'capability `{entry.capability}` must declare at least one decision axis'
            )
        for axis in entry.decision_axes:
            if axis not in allowed_axes:
                issues.append(
                    f'capability `{entry.capability}` uses unknown decision axis `{axis}`'
                )
        for axis in entry.recommended_facets:
            if axis not in set(entry.decision_axes):
                issues.append(
                    f'capability `{entry.capability}` recommended facet axis `{axis}` '
                    'is not declared in decision_axes'
                )
    return issues


def _validate_recommended_facets(
    profiles: Mapping[str, CapabilityProfile],
    *,
    facet_axes: Mapping[str, tuple[str, ...]],
) -> list[str]:
    issues: list[str] = []
    for entry in profiles.values():
        for axis, values in entry.recommended_facets.items():
            allowed = facet_axes.get(axis)
            if allowed is None:
                issues.append(
                    f'capability `{entry.capability}` uses unknown recommended facet axis `{axis}`'
                )
                continue
            allowed_values = set(allowed)
            if not values:
                issues.append(
                    f'capability `{entry.capability}` recommended facet axis `{axis}` has no values'
                )
                continue
            for value in values:
                if value not in allowed_values:
                    issues.append(
                        f'capability `{entry.capability}` uses unknown recommended facet value '
                        f'`{value}` for axis `{axis}`'
                    )
    return issues


def _validate_profile_coverage(
    profiles: Mapping[str, CapabilityProfile],
    *,
    required_coverage_axes: Iterable[str],
    authority_axis_groups: Iterable[Iterable[str]],
) -> list[str]:
    issues: list[str] = []
    required_axes = tuple(required_coverage_axes)
    axis_groups = tuple(tuple(group) for group in authority_axis_groups)
    for entry in profiles.values():
        declared_axes = set(entry.decision_axes) | set(entry.recommended_facets)
        for axis in required_axes:
            if axis not in declared_axes:
                issues.append(
                    f'capability `{entry.capability}` must declare required coverage axis `{axis}`'
                )
        for group in axis_groups:
            if declared_axes.isdisjoint(group):
                issues.append(
                    f'capability `{entry.capability}` must declare one authority coverage axis '
                    f'from: {", ".join(group)}'
                )
    return issues


def _validate_owner_tuple_uniqueness(
    profiles: Mapping[str, CapabilityProfile],
) -> list[str]:
    seen: dict[tuple[str, str, str], str] = {}
    issues: list[str] = []
    for entry in profiles.values():
        owner_tuple = (
            entry.family,
            entry.owner_object,
            entry.primary_invariant,
        )
        previous = seen.get(owner_tuple)
        if previous is not None and previous != entry.capability:
            issues.append(
                'capabilities `{}` and `{}` share owner tuple `{}`'.format(
                    previous,
                    entry.capability,
                    ' / '.join(owner_tuple),
                )
            )
            continue
        seen[owner_tuple] = entry.capability
    return issues


def _validate_routing_question_uniqueness(
    profiles: Mapping[str, CapabilityProfile],
) -> list[str]:
    seen: dict[str, str] = {}
    issues: list[str] = []
    for entry in profiles.values():
        question = entry.routing_question
        previous = seen.get(question)
        if previous is not None and previous != entry.capability:
            issues.append(
                f'capabilities `{previous}` and `{entry.capability}` share the same routing_question'
            )
            continue
        seen[question] = entry.capability
    return issues
