"""Governance projection adapter protocols.

Responsibility: define bounded outcome projection publication adapter contracts.
Usage: implement this protocol for runtime adapters that publish outcome projection refs.
Boundary: protocol declaration only; no projection publication, provider execution, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import Protocol

# ============================================================================
# Protocols
# ============================================================================


class GovernanceProjectionPublisher(Protocol):
    """Protocol for outcome projection publication adapters."""

    def publish_projection(self, outcome: object) -> object:
        """Return bounded projection refs."""
