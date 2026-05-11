"""OpenSpec change routing surface owner.

Responsibility: define, build, and read routed proposal surfaces for tracked OpenSpec changes.
Usage: import from change-surface aggregation, changed-surface aggregation, and focused routing tests.
Boundary: routing-surface aggregation only; routing-entry readers and findings projections stay external.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_compat.runtime.attrs import frozen
from di_effect_tooling.repo.openspec_change.routing.entries.model import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing.entries.reading import (
    read_change_routing_entries_for_change_folder,
)
from di_effect_tooling.repo.openspec_change.routing.entries.reading import (
    read_change_routing_entries_for_folder,
)
from di_effect_tooling.repo.openspec_change.routing.findings.model import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_change.routing.findings.projection import (
    routing_findings_for_entries,
)
from di_effect_tooling.repo.openspec_change.routing.findings.projection import (
    routing_governance_findings_for_entries,
)
from di_effect_tooling.repo.openspec_change.surface.changed import ACTIVE_CHANGE_STATE

# ============================================================================
# Public API
# ============================================================================


@frozen
class OpenSpecChangeRoutingSurface:
    """One routed OpenSpec proposal surface for a tracked change."""

    entries: Tuple[ChangeRoutingEntry, ...] = ()
    governance_findings: Tuple[OpenSpecRoutingFinding, ...] = ()
    findings: Tuple[OpenSpecRoutingFinding, ...] = ()


def build_change_routing_surface(entries: Sequence) -> OpenSpecChangeRoutingSurface:
    """Return one routing surface built from routing entries."""
    resolved_entries = tuple(entries)
    return OpenSpecChangeRoutingSurface(
        entries=resolved_entries,
        governance_findings=routing_governance_findings_for_entries(resolved_entries),
        findings=routing_findings_for_entries(resolved_entries),
    )


def read_change_routing_surface_for_change_folder(
    folder: Path,
    *,
    state: str = ACTIVE_CHANGE_STATE,
    live_capabilities: Optional[Set[str]] = None,
) -> OpenSpecChangeRoutingSurface:
    """Return one routing surface for a tracked change folder."""
    return build_change_routing_surface(
        read_change_routing_entries_for_change_folder(
            folder,
            state=state,
            live_capabilities=live_capabilities,
        )
    )


def read_change_routing_surface_for_folder(
    root: Path,
    folder: Path,
    *,
    state: str = ACTIVE_CHANGE_STATE,
    live_capabilities: Optional[Set[str]] = None,
) -> OpenSpecChangeRoutingSurface:
    """Return one routing surface for a tracked change folder under a repo root."""
    return build_change_routing_surface(
        read_change_routing_entries_for_folder(
            root,
            folder,
            state=state,
            live_capabilities=live_capabilities,
        )
    )
