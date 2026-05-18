"""Governance publication adapter protocols.

Responsibility: define bounded evidence and Chronicle publication adapter contracts.
Usage: implement these protocols for runtime adapters that publish local or external refs.
Boundary: protocol declarations only; no publication, provider execution, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import Protocol

# ============================================================================
# Protocols
# ============================================================================


class GovernanceEvidencePublisher(Protocol):
    """Protocol for local or external evidence publication adapters."""

    def publish_evidence(self, evidence_bundle: object) -> object:
        """Return bounded evidence publication refs."""


class GovernanceChroniclePublisher(Protocol):
    """Protocol for Chronicle event publication adapters."""

    def publish_chronicle(self, chronicle_event: object) -> object:
        """Return bounded Chronicle refs."""
