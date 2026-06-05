"""OpenSpec routing facet-axis coverage helpers.

Responsibility: derive dynamic-facet axis coverage from proposal usage and live capability profiles.
Usage: import from routing snapshot construction when building the facet coverage payload.
Boundary: pure in-memory projection; no filesystem reads and no ownership decisions.
"""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from attrs import define
from attrs import field

# ============================================================================
# Public API
# ============================================================================


@define
class FacetValueUsage:
    """Mutable proposal-history usage bucket for one facet axis value."""

    count: int = 0
    capabilities: set[str] = field(factory=set)


def build_facet_axes(
    facet_counts: Mapping[str, dict[str, FacetValueUsage]],
    facet_registry: Mapping[str, tuple[str, ...]],
    *,
    profiles: Mapping[str, object],
) -> list[dict[str, object]]:
    """Build facet-axis coverage rows from proposal usage and live profile metadata."""
    profile_axis_usage = _profile_axis_usage(profiles)
    axes: list[dict[str, object]] = []
    for axis in sorted(facet_registry):
        values = facet_counts.get(axis, {})
        used_values: list[dict[str, object]] = []
        entry_count = 0
        for value in sorted(values):
            usage = values[value]
            entry_count += usage.count
            used_values.append(
                {
                    'value': value,
                    'count': usage.count,
                    'capabilities': sorted(usage.capabilities),
                }
            )
        profile_capabilities = sorted(profile_axis_usage.get(axis, ()))
        axes.append(
            {
                'axis': axis,
                'allowed_values': list(facet_registry[axis]),
                'entry_count': entry_count,
                'used_values': used_values,
                'profile_capabilities': profile_capabilities,
                'profile_usage_count': len(profile_capabilities),
            }
        )
    return axes


# ============================================================================
# Private Helpers
# ============================================================================


def _profile_axis_usage(profiles: Mapping[str, object]) -> dict[str, set[str]]:
    usage: dict[str, set[str]] = {}
    for capability, profile in profiles.items():
        capability_text = str(capability).strip()
        if not capability_text:
            continue
        for axis in _profile_axes(profile):
            usage.setdefault(axis, set()).add(capability_text)
    return usage


def _profile_axes(profile: object) -> tuple[str, ...]:
    axes = set(_tuple_field(profile, 'decision_axes'))
    recommended_facets = getattr(profile, 'recommended_facets', {})
    if isinstance(recommended_facets, dict):
        axes.update(str(axis).strip() for axis in recommended_facets if str(axis).strip())
    return tuple(sorted(axes))


def _tuple_field(entry: object, field: str) -> tuple[str, ...]:
    value = getattr(entry, field, ())
    if not isinstance(value, tuple):
        return ()
    return tuple(str(item).strip() for item in value if str(item).strip())
