"""OpenSpec routing capability resolution."""

# ============================================================================
# Imports
# ============================================================================

from typing import Set

from di_effect_tooling.repo.openspec_change.model.proposal_contract.model import (
    ProposalCapabilityEntry,
)
from di_effect_tooling.repo.openspec_change.routing.entries.model import _RouteResolution

# ============================================================================
# Public API
# ============================================================================


def normalize_capability(
    entry: ProposalCapabilityEntry,
    *,
    live_capabilities: Set[str],
) -> _RouteResolution:
    """Resolve one capability entry by exact live capability name only."""
    candidate = str(entry.capability or '').strip()
    if candidate in live_capabilities:
        return _RouteResolution(
            normalized_capability=candidate,
            route_resolution='direct',
        )
    return _unknown_route_resolution()


# ============================================================================
# Private Helpers
# ============================================================================


def _unknown_route_resolution() -> _RouteResolution:
    return _RouteResolution(
        normalized_capability=None,
        route_resolution='unknown',
    )
