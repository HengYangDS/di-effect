"""Proposal capability contract data model."""

# ============================================================================
# Imports
# ============================================================================

from di_effect_foundation.runtime.attrs import field
from di_effect_foundation.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ProposalCapabilityEntry:
    """One parsed capability bullet from a proposal."""

    section: str
    capability: str
    metadata: str
    primary_invariant: str | None
    change: str | None
    reason: str | None
    subject: str | None
    reuse: str | None
    dynamic_facets: dict[str, tuple[str, ...]]


@frozen
class ProposalCapabilityContract:
    """Parsed and validated proposal capability contract for one proposal file."""

    exists: bool
    sections: dict[str, tuple[ProposalCapabilityEntry, ...]] = field(factory=dict)
    section_capabilities: dict[str, tuple[str, ...]] = field(factory=dict)
    seen_titles: tuple[str, ...] = ()
    issues: tuple[str, ...] = ()
