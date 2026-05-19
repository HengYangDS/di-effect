"""OpenSpec change-routing entry models."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ChangeRoutingEntry:
    """One routed capability entry from a tracked change proposal."""

    change_name: str
    state: str
    section: str
    capability: str
    normalized_capability: str | None
    subject: str | None
    reuse: str | None
    primary_invariant: str | None
    change: str | None
    reason: str | None
    dynamic_facets: dict[str, tuple[str, ...]]
    facet_issues: tuple[str, ...]
    proposal_path: str
    route_resolution: str


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _RouteResolution:
    normalized_capability: str | None
    route_resolution: str


@frozen
class _FacetResolution:
    dynamic_facets: dict[str, tuple[str, ...]]
    facet_issues: tuple[str, ...]
