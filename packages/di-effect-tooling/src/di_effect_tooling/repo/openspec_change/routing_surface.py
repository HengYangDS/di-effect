"""Shared OpenSpec change-routing surface helpers.

Responsibility: Combine routed proposal entries and derived routing findings into one SSOT value.
Usage: Import from OpenSpec change audits, aggregates, and policy surfaces needing one routing view.
Boundary: Local filesystem inspection only through underlying routing readers.
"""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import Mapping
from typing import Optional
from typing import Sequence
from typing import Set
from typing import Tuple

from di_effect_compat.attrs import frozen
from di_effect_tooling.repo.openspec_change.routing import ACTIVE_CHANGE_STATE
from di_effect_tooling.repo.openspec_change.routing import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.routing import (
    read_change_routing_entries_for_change_folder,
)
from di_effect_tooling.repo.openspec_change.routing import read_change_routing_entries_for_folder
from di_effect_tooling.repo.openspec_routing_findings import OpenSpecRoutingFinding
from di_effect_tooling.repo.openspec_routing_findings import routing_findings_for_entries
from di_effect_tooling.repo.openspec_routing_findings import routing_governance_findings_for_entries

# ============================================================================
# Exports
# ============================================================================

__all__ = [
    'OpenSpecChangeRoutingSurface',
    'build_change_routing_surface',
    'read_change_routing_surface_for_change_folder',
    'read_change_routing_surface_for_folder',
]

# ============================================================================
# Types and Constants
# ============================================================================


@frozen
class OpenSpecChangeRoutingSurface:
    """One routed OpenSpec proposal surface for a tracked change.

    Attributes:
        entries (Tuple[ChangeRoutingEntry, ...]): Routed proposal entries for the change.
        governance_findings (Tuple[OpenSpecRoutingFinding, ...]): Gate-grade routing governance
            findings for the same entries.
        findings (Tuple[OpenSpecRoutingFinding, ...]): Diagnostic routing findings for the same
            entries.
    """

    entries: Tuple[ChangeRoutingEntry, ...] = ()
    governance_findings: Tuple[OpenSpecRoutingFinding, ...] = ()
    findings: Tuple[OpenSpecRoutingFinding, ...] = ()


# ============================================================================
# Public API
# ============================================================================


def build_change_routing_surface(
    entries: Sequence[ChangeRoutingEntry],
) -> OpenSpecChangeRoutingSurface:
    """Return one routing surface built from routing entries.

    Args:
        entries (Sequence[ChangeRoutingEntry]): Routed proposal entries to aggregate.

    Returns:
        OpenSpecChangeRoutingSurface: Routing surface built from the entries.
    """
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
    alias_map: Optional[Mapping[str, str]] = None,
) -> OpenSpecChangeRoutingSurface:
    """Return one routing surface for a tracked change folder.

    Args:
        folder (Path): Tracked change folder.
        state (str): Change state for the folder.
        live_capabilities (Optional[Set[str]]): Optional preloaded live capability names.
        alias_map (Optional[Mapping[str, str]]): Optional preloaded capability alias mapping.

    Returns:
        OpenSpecChangeRoutingSurface: Routing surface for the folder.
    """
    return build_change_routing_surface(
        read_change_routing_entries_for_change_folder(
            folder,
            state=state,
            live_capabilities=live_capabilities,
            alias_map=alias_map,
        )
    )


def read_change_routing_surface_for_folder(
    root: Path,
    folder: Path,
    *,
    state: str = ACTIVE_CHANGE_STATE,
    live_capabilities: Optional[Set[str]] = None,
    alias_map: Optional[Mapping[str, str]] = None,
) -> OpenSpecChangeRoutingSurface:
    """Return one routing surface for a tracked change folder under a repo root.

    Args:
        root (Path): Repository root.
        folder (Path): Tracked change folder.
        state (str): Change state for the folder.
        live_capabilities (Optional[Set[str]]): Optional preloaded live capability names.
        alias_map (Optional[Mapping[str, str]]): Optional preloaded capability alias mapping.

    Returns:
        OpenSpecChangeRoutingSurface: Routing surface for the folder.
    """
    return build_change_routing_surface(
        read_change_routing_entries_for_folder(
            root,
            folder,
            state=state,
            live_capabilities=live_capabilities,
            alias_map=alias_map,
        )
    )
