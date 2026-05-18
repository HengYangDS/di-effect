"""Governance proof adapter protocols.

Responsibility: define bounded proof execution adapter contracts for governance runtimes.
Usage: implement this protocol for runtime adapters that produce proof refs.
Boundary: protocol declaration only; no proof execution, provider execution, or mutation.
"""

# ============================================================================
# Imports
# ============================================================================

from typing_extensions import Protocol

# ============================================================================
# Protocols
# ============================================================================


class GovernanceProofRunner(Protocol):
    """Protocol for explicit proof execution adapters."""

    def run_proofs(self, plan: object, evidence_bundle: object) -> object:
        """Return bounded proof refs for one transition plan."""
