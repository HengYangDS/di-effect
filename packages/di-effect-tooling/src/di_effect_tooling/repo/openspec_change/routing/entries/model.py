"""OpenSpec change-routing entry models."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen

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
    normalized_capability: Optional[str]
    subject: Optional[str]
    reuse: Optional[str]
    primary_invariant: Optional[str]
    change: Optional[str]
    reason: Optional[str]
    dynamic_facets: Dict[str, Tuple[str, ...]]
    facet_issues: Tuple[str, ...]
    proposal_path: str
    route_resolution: str


# ============================================================================
# Private Helpers
# ============================================================================


@frozen
class _RouteResolution:
    """Internal canonical route resolution result."""

    normalized_capability: Optional[str]
    route_resolution: str


@frozen
class _FacetResolution:
    """Internal normalized facet resolution result."""

    dynamic_facets: Dict[str, Tuple[str, ...]]
    facet_issues: Tuple[str, ...]
