"""Proposal capability section projections."""

# ============================================================================
# Imports
# ============================================================================

from collections.abc import Mapping

from di_effect_tooling.repo.openspec_change.metadata.capabilities import (
    MODIFIED_CAPABILITIES_SECTION,
)
from di_effect_tooling.repo.openspec_change.metadata.capabilities import NEW_CAPABILITIES_SECTION
from di_effect_tooling.repo.openspec_change.model.proposal_contract.model import (
    ProposalCapabilityEntry,
)

# ============================================================================
# Public API
# ============================================================================


def empty_proposal_capability_sections() -> dict[str, tuple[ProposalCapabilityEntry, ...]]:
    """Return the canonical empty proposal capability section mapping."""
    return {NEW_CAPABILITIES_SECTION: (), MODIFIED_CAPABILITIES_SECTION: ()}


def complete_section_mapping(
    sections: Mapping[str, tuple[ProposalCapabilityEntry, ...]],
) -> dict[str, tuple[ProposalCapabilityEntry, ...]]:
    """Return parsed sections with the required keys always present."""
    complete = empty_proposal_capability_sections()
    complete.update(sections)
    return complete


def section_capabilities(
    sections: Mapping[str, tuple[ProposalCapabilityEntry, ...]],
) -> dict[str, tuple[str, ...]]:
    """Return ordered capability names per section."""
    names: dict[str, tuple[str, ...]] = {}
    for title, entries in sections.items():
        ordered: list[str] = []
        for entry in entries:
            if entry.capability not in ordered:
                ordered.append(entry.capability)
        names[title] = tuple(ordered)
    return names
