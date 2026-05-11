"""Proposal capability contract data model."""

# ============================================================================
# Imports
# ============================================================================

from typing import Dict
from typing import Optional
from typing import Tuple

from di_effect_compat.runtime.attrs import field
from di_effect_compat.runtime.attrs import frozen

# ============================================================================
# Public API
# ============================================================================


@frozen
class ProposalCapabilityEntry:
    """One parsed capability bullet from a proposal."""

    section: str
    capability: str
    metadata: str
    primary_invariant: Optional[str]
    change: Optional[str]
    reason: Optional[str]
    subject: Optional[str]
    reuse: Optional[str]
    dynamic_facets: Dict[str, Tuple[str, ...]]


@frozen
class ProposalCapabilityContract:
    """Parsed and validated proposal capability contract for one proposal file."""

    exists: bool
    sections: Dict[str, Tuple[ProposalCapabilityEntry, ...]] = field(factory=dict)
    section_capabilities: Dict[str, Tuple[str, ...]] = field(factory=dict)
    seen_titles: Tuple[str, ...] = ()
    issues: Tuple[str, ...] = ()
