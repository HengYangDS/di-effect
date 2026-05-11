"""OpenSpec routing entry readers."""

# ============================================================================
# Imports
# ============================================================================

from pathlib import Path
from typing import List
from typing import Mapping
from typing import Optional
from typing import Set
from typing import Tuple

from di_effect_tooling.repo.openspec_change.metadata.capabilities import (
    MODIFIED_CAPABILITIES_SECTION,
)
from di_effect_tooling.repo.openspec_change.metadata.capabilities import NEW_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_change.model.proposal_contract.model import (
    ProposalCapabilityEntry,
)
from di_effect_tooling.repo.openspec_change.model.proposal_contract.reading import (
    read_proposal_capability_contract,
)
from di_effect_tooling.repo.openspec_change.routing.entries.capability_resolution import (
    normalize_capability,
)
from di_effect_tooling.repo.openspec_change.routing.entries.facet_resolution import (
    normalize_entry_facets,
)
from di_effect_tooling.repo.openspec_change.routing.entries.model import ChangeRoutingEntry
from di_effect_tooling.repo.openspec_change.surface.changed import ACTIVE_CHANGE_STATE
from di_effect_tooling.repo.openspec_change.surface.changed import ARCHIVED_CHANGE_STATE
from di_effect_tooling.repo.openspec_change.surface.changed import active_change_dirs
from di_effect_tooling.repo.openspec_change.surface.changed import archived_change_dirs
from di_effect_tooling.repo.openspec_change.surface.changed import infer_repo_root_from_change_dir
from di_effect_tooling.repo.openspec_spec.sources.capability_profiles.loading.discovery import (
    live_capability_dirs,
)
from di_effect_tooling.repo.openspec_spec.sources.dynamic_facets.loading import (
    load_dynamic_facet_axes,
)
from di_effect_tooling.repo.paths.strings import relative_posix_path

# ============================================================================
# Public API
# ============================================================================


def read_change_routing_entries(
    root: Path,
) -> Tuple[ChangeRoutingEntry, ...]:
    """Return routed proposal entries from active and archived changes."""
    resolved_live_capabilities = _resolve_live_capabilities(root, None)
    facet_axes = load_dynamic_facet_axes()
    entries: List[ChangeRoutingEntry] = []
    for state, folders in (
        (ACTIVE_CHANGE_STATE, active_change_dirs(root)),
        (ARCHIVED_CHANGE_STATE, archived_change_dirs(root)),
    ):
        for folder in folders:
            entries.extend(
                read_change_routing_entries_for_folder(
                    root,
                    folder,
                    state=state,
                    live_capabilities=resolved_live_capabilities,
                    facet_axes=facet_axes,
                )
            )
    return tuple(entries)


def read_change_routing_entries_for_change_folder(
    folder: Path,
    *,
    state: str = ACTIVE_CHANGE_STATE,
    live_capabilities: Optional[Set[str]] = None,
    facet_axes: Optional[Mapping[str, Tuple[str, ...]]] = None,
) -> Tuple[ChangeRoutingEntry, ...]:
    """Return routed proposal entries for one tracked change folder."""
    return read_change_routing_entries_for_folder(
        infer_repo_root_from_change_dir(folder),
        folder,
        state=state,
        live_capabilities=live_capabilities,
        facet_axes=facet_axes,
    )


def read_change_routing_entries_for_folder(
    root: Path,
    folder: Path,
    *,
    state: str = ACTIVE_CHANGE_STATE,
    live_capabilities: Optional[Set[str]] = None,
    facet_axes: Optional[Mapping[str, Tuple[str, ...]]] = None,
) -> Tuple[ChangeRoutingEntry, ...]:
    """Return routed proposal entries for one tracked change folder."""
    proposal_path = folder / 'proposal.md'
    if not proposal_path.is_file():
        return ()
    contract = read_proposal_capability_contract(proposal_path)
    return _build_routing_entries_for_folder(
        root=root,
        folder=folder,
        state=state,
        sections=contract.sections,
        live_capabilities=_resolve_live_capabilities(root, live_capabilities),
        facet_axes=facet_axes or load_dynamic_facet_axes(),
    )


# ============================================================================
# Private Helpers
# ============================================================================


def _build_routing_entries_for_folder(
    *,
    root: Path,
    folder: Path,
    state: str,
    sections: Mapping[str, Tuple[ProposalCapabilityEntry, ...]],
    live_capabilities: Set[str],
    facet_axes: Mapping[str, Tuple[str, ...]],
) -> Tuple[ChangeRoutingEntry, ...]:
    entries: List[ChangeRoutingEntry] = []
    proposal_rel = relative_posix_path(root, folder / 'proposal.md')
    for section_name in (NEW_CAPABILITIES_SECTION, MODIFIED_CAPABILITIES_SECTION):
        for entry in sections.get(section_name, ()):
            route_resolution = normalize_capability(
                entry,
                live_capabilities=live_capabilities,
            )
            facet_resolution = normalize_entry_facets(
                entry,
                facet_axes=facet_axes,
            )
            entries.append(
                ChangeRoutingEntry(
                    change_name=folder.name,
                    state=state,
                    section=section_name,
                    capability=entry.capability,
                    normalized_capability=route_resolution.normalized_capability,
                    subject=entry.subject,
                    reuse=entry.reuse,
                    primary_invariant=entry.primary_invariant,
                    change=entry.change,
                    reason=entry.reason,
                    dynamic_facets=facet_resolution.dynamic_facets,
                    facet_issues=facet_resolution.facet_issues,
                    proposal_path=proposal_rel,
                    route_resolution=route_resolution.route_resolution,
                )
            )
    return tuple(entries)


def _resolve_live_capabilities(root: Path, live_capabilities: Optional[Set[str]]) -> Set[str]:
    if live_capabilities is not None:
        return set(live_capabilities)
    return {capability_dir.name for capability_dir in live_capability_dirs(root)}
